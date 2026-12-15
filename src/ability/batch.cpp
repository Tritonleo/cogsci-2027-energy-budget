// Local Qwen2.5 ChatML. Equal token prefixes share a KV entry with a list
// of sequence IDs. Each distinct suffix and each sample has its own history.
#include <llama.h>
#include <ggml-backend.h>
#include <chrono>
#include <iostream>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
using namespace std;

string hexstr(const string &s) {
    ostringstream out;
    for (unsigned char c : s) out << hex << setfill('0') << setw(2) << int(c);
    return out.str();
}
struct Row {
    string id, text, reason;
    uint32_t seed;
    vector<llama_token> prompt, generated;
    llama_sampler *sampler;
};
struct Node {
    llama_token token;
    int pos;
    vector<llama_seq_id> seq;
    map<llama_token, int> children;
    bool last = false;
};

int main(int argc, char **argv) {
    if (argc != 3) return 1;
    ggml_backend_load_all_from_path(argv[1]);
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.load_mode = LLAMA_LOAD_MODE_MMAP;
    mp.use_extra_bufts = false;
    mp.n_gpu_layers = 0;
    auto model = llama_model_load_from_file(argv[2], mp);
    if (!model) return 2;
    auto vocab = llama_model_get_vocab(model);
    vector<Row> rows;
    vector<Node> tree(1);
    string line;
    while (getline(cin,line)) {
        Row r{};
        istringstream in(line);
        string msg;
        if (!(in >> r.id >> r.seed) || !getline(in,msg) || msg.size() < 2) return 3;
        msg.erase(0,1);
        const string p = "<|im_start|>system\n请按题目要求作答。<|im_end|>\n"
                         "<|im_start|>user\n" + msg + "<|im_end|>\n<|im_start|>assistant\n";
        r.prompt.resize(1024);
        int n = llama_tokenize(vocab,p.data(),p.size(),r.prompt.data(),1024,false,true);
        if (n <= 0) return 4;
        r.prompt.resize(n);
        int parent = 0;
        for (int t=0;t<n;t++) {
            auto tok = r.prompt[t];
            if (!tree[parent].children.count(tok)) {
                tree[parent].children[tok] = tree.size();
                tree.push_back({tok,t,{},{},false});
            }
            parent = tree[parent].children.at(tok);
            tree[parent].seq.push_back(rows.size());
        }
        if (tree[parent].last || tree[parent].seq.size()!=1) return 5;
        tree[parent].last = true;
        r.sampler=llama_sampler_chain_init(llama_sampler_chain_default_params());
        llama_sampler_chain_add(r.sampler,llama_sampler_init_top_k(40));
        llama_sampler_chain_add(r.sampler,llama_sampler_init_top_p(0.90f,1));
        llama_sampler_chain_add(r.sampler,llama_sampler_init_temp(0.70f));
        llama_sampler_chain_add(r.sampler,llama_sampler_init_dist(r.seed));
        rows.push_back(r);
    }
    if (rows.empty() || rows.size()>128) return 6;
    constexpr int limit=16, capacity=768;
    auto cp=llama_context_default_params();
    cp.n_ctx=((tree.size()+limit*rows.size()+255)/256)*256;
    cp.n_seq_max=rows.size();
    cp.n_batch=cp.n_ubatch=capacity;
    cp.n_outputs_max=rows.size();
    cp.n_outputs_max_per_seq=1;
    cp.n_threads=cp.n_threads_batch=4;
    cp.kv_unified=true;
    cp.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_ENABLED;
    cerr<<"distinct prompt tokens "<<tree.size()-1<<", sequences "<<rows.size()<<endl;
    auto ctx=llama_init_from_model(model,cp);
    if (!ctx) return 7;
    auto batch=llama_batch_init(capacity,0,cp.n_seq_max);
    batch.n_tokens=0;
    auto add = [&](llama_token tok, int pos, const vector<llama_seq_id>&seq, bool last){
        int i=batch.n_tokens++;
        batch.token[i]=tok;
        batch.pos[i]=pos;
        batch.n_seq_id[i]=seq.size();
        copy(seq.begin(),seq.end(),batch.seq_id[i]);
        batch.logits[i]=last;
    };
    auto start=chrono::steady_clock::now();
    auto evaluate = [&](){
        if (!batch.n_tokens) return;
        if (int rc=llama_decode(ctx,batch)) throw runtime_error("decode "+to_string(rc));
        llama_synchronize(ctx);
        cerr << "evaluated " << batch.n_tokens << " tokens, elapsed "
             << chrono::duration<double>(chrono::steady_clock::now()-start).count()<<endl;
        for (int i=0;i<batch.n_tokens;i++) if (batch.logits[i]) {
            int j=batch.seq_id[i][0];
            auto &r=rows.at(j);
            auto token=llama_sampler_sample(r.sampler,ctx,i);
            r.generated.push_back(token);
            if (llama_vocab_is_eog(vocab,token)) r.reason="eog";
            else {
                char buf[1024];
                int n=llama_token_to_piece(vocab,token,buf,sizeof(buf),0,true);
                if (n<0) throw runtime_error("token conversion");
                r.text.append(buf,n);
                if (r.text.find('\n')!=string::npos) r.reason="newline";
                else if (r.generated.size()>=limit) r.reason="length";
            }
        }
        batch.n_tokens=0;
    };
    // Insertion order always places a prefix before its descendants.
    for (size_t i=1;i<tree.size();i++) {
        auto &node=tree[i];
        add(node.token,node.pos,node.seq,node.last);
        if (batch.n_tokens==capacity) evaluate();
    }
    evaluate();
    while (true) {
        for (int j=0;j<int(rows.size());j++) {
            auto &r=rows[j];
            if (r.generated.empty()) throw runtime_error("missing initial response");
            if (r.reason.empty()) add(r.generated.back(),r.prompt.size()+r.generated.size()-1,{j},true);
        }
        if (!batch.n_tokens) break;
        evaluate();
    }
    for (auto &r:rows) {
        cout<<r.id<<"\t"<<r.seed<<"\t"<<r.reason<<"\t"<<hexstr(r.text)<<"\t";
        for (auto t:r.prompt) cout<<t<<' ';
        cout<<'\t';
        for (auto t:r.generated) cout<<t<<' ';
        cout<<endl;
        llama_sampler_free(r.sampler);
    }
    llama_batch_free(batch);
    llama_free(ctx);
    llama_model_free(model);
    llama_backend_free();
}
