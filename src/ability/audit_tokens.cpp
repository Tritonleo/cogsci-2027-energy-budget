// Decode archived tokens with the pinned model's vocabulary, without inference.
#include <llama.h>
#include <ggml-backend.h>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <vector>
using namespace std;
int main(int argc, char** argv) {
    if (argc!=3) return 1;
    ggml_backend_load_all_from_path(argv[1]);
    llama_backend_init();
    auto mp=llama_model_default_params();
    mp.vocab_only=true;
    auto model=llama_model_load_from_file(argv[2],mp);
    if (!model) return 2;
    auto v=llama_model_get_vocab(model);
    string line;
    while (getline(cin,line)) {
        istringstream stream(line);
        vector<llama_token> tokens;
        llama_token id;
        while (stream>>id) tokens.push_back(id);
        if (tokens.empty()) return 3;
        int eog=llama_vocab_is_eog(v,tokens.back());
        char text[8192];
        int n=llama_detokenize(v,tokens.data(),tokens.size()-eog,text,sizeof(text),false,true);
        if (n<0) return 4;
        cout<<eog<<" ";
        for (int i=0;i<n;i++) cout<<hex<<setw(2)<<setfill('0')<<int((unsigned char)text[i]);
        cout<<"\n";
    }
    llama_model_free(model);
    llama_backend_free();
}
