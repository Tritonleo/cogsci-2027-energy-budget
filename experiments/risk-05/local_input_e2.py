"""Local one-run credential entry. Never accept keys in CLI arguments."""
import os
import re


def protected(stages,mode):
    names={'DS':'DEEPSEEK_API_KEY','Q':'OPENROUTER_API_KEY'}
    labels={'DS':'DeepSeek 官方 API Key','Q':'OpenRouter API Key（用于 Alibaba 的 Qwen）'}
    keys={k:os.environ.get(names[k],'').strip() for k in stages}
    valid=lambda s:bool(re.fullmatch(r'[a-zA-Z0-9_-]{16,256}',s))
    missing=[k for k in stages if not valid(keys[k])]
    if not missing:
        return keys
    import tkinter as tk
    window=tk.Tk()
    window.title("CogSci 2027 · 研究 05 · 实验二")
    window.resizable(False,False)
    window.attributes("-topmost",True)
    box=tk.Frame(window,padx=26,pady=18)
    box.pack()
    tk.Label(box,text="研究 05 · 实验二",font=("Microsoft YaHei UI",14,"bold")).pack(anchor="w")
    action="开始实验" if mode=="collect" else "只检查授权"
    msg=("两家合计最多 6,016 次，预计 63 元，硬上限 85 元。无充值。"
         if mode=="collect" else "仅检查账户及渠道，不发送实验请求。")
    tk.Label(box,text=msg+"\n凭据仅交给对应的 api.deepseek.com 或 openrouter.ai。"
        "\n只用于本机此次进程，不保存到文件或 GitHub。请使用有效且未泄露的密钥。",
        justify="left",pady=10).pack(anchor="w")
    fields={}
    for k in missing:
        tk.Label(box,text=labels[k]).pack(anchor="w",pady=4)
        entry=tk.Entry(box,width=58,show="*",exportselection=False,font=("Consolas",12))
        entry.pack(fill="x",ipady=5)
        fields[k]=entry
    notify=tk.Label(box,text="30 分钟内未输入将退出。",fg="#506269")
    notify.pack(anchor="w",pady=8)
    def submit(event=None):
        for k,entry in fields.items():
            if not valid(entry.get().strip()):
                notify.configure(text="请检查 "+labels[k]+" 的格式。",fg="#a33827")
                return
        for k,entry in fields.items():
            keys[k]=entry.get().strip()
            entry.delete(0,tk.END)
        window.destroy()
    tk.Button(box,text=" "+action+" ",command=submit).pack(side="right")
    tk.Button(box,text=" 取消 ",command=window.destroy).pack(side="right",padx=12)
    window.bind("<Return>",submit)
    window.bind("<Escape>",lambda event:window.destroy())
    window.after(1800000,window.destroy)
    window.update_idletasks()
    window.geometry("+%d+%d" % ((window.winfo_screenwidth()-window.winfo_width())//2,
                                 (window.winfo_screenheight()-window.winfo_height())//2))
    window.after(1800,lambda:window.attributes("-topmost",False))
    fields[missing[0]].focus_set()
    print("Local masked entry ready",','.join(missing),flush=True)
    window.mainloop()
    if not all(valid(v) for v in keys.values()):raise SystemExit('Cancelled. No new requests.')
    return keys
