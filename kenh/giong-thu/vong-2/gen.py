import sys, time, subprocess, os, numpy as np, soundfile as sf, librosa
from vieneu import Vieneu
t=Vieneu(); P=lambda n:t.get_preset_voice(n)
E=lambda n:np.asarray(P(n)["speaker_emb"],np.float32); C=lambda n:np.asarray(P(n)["codes"],np.int64)
bl=lambda a,b,k:E(a)*(1-k)+E(b)*k
V={ # emb, codes, pitch
"A-adam-bua":(E("Adam bựa"),C("Adam bựa"),1.12),
"B-adam-nhay-bua":(E("Adam"),C("Adam bựa"),1.14),
"C-minhtriet-bua":(E("Minh Triết"),C("Adam bựa"),1.14),
"D-thaison-adam":(bl("Thái Sơn","Adam",.5),C("Adam"),1.16),
"E-xuanvinh-bua":(bl("Xuân Vĩnh","Adam",.4),C("Adam bựa"),1.12),
"F-quoctuan":(E("Quốc Tuấn"),C("Quốc Tuấn"),1.12),
"G-adam-cao":(E("Adam"),C("Adam"),1.2),
"H-phamtuyen-adam":(bl("Phạm Tuyên","Adam",.5),C("Phạm Tuyên"),1.14)}
T=["Ở con hẻm này, dép để trước cửa nhà luôn tự quay mũi về phía chủ của nó!","Con nít trốn học hả? Má nhìn dép một cái là biết liền!",
"Chú Bảy nói đi họp tổ dân phố. Mà đôi dép thì chỉ thẳng vô quán nhậu!","Còn tôi thì khôn hơn. Tôi đi chân không!","[cười] Rồi tôi đạp trúng cục gạch."]
def trim(x):
    q=np.flatnonzero(np.abs(x)>.02*np.abs(x).max()); return x[max(0,q[0]-600):q[-1]+2500]
os.makedirs("out",exist_ok=True); syl=sum(len(s.replace("[cười]","").split()) for s in T)
def f0(x):
    y=librosa.resample(x,orig_sr=48000,target_sr=16000); f,v,_=librosa.pyin(y,fmin=80,fmax=520,sr=16000,frame_length=1024,hop_length=320); f=f[v&~np.isnan(f)]; return f
which=sys.argv[1].split(",")
for n,(e,c,p) in V.items():
    if n[0] not in which: continue
    a=time.time(); parts=[]
    for i,s in enumerate(T):
        takes=[trim(np.asarray(t.infer(s,voice={"speaker_emb":e.astype(np.float32),"codes":c},temperature=.95),dtype=np.float32).reshape(-1)) for _ in range(2)]
        # keep the livelier take that is not abnormally long
        L=[len(k) for k in takes]; sc=[np.std(12*np.log2(f0(k)))-(9 if len(k)>1.35*min(L) else 0) for k in takes]
        parts+=[takes[int(np.argmax(sc))],np.zeros(int(48000*(.32 if i==3 else .16)),np.float32)]
    x=np.concatenate(parts); r=syl/(len(x)/48000); tempo=min(1.4,max(1,4.9/r)); sf.write(f"out/{n}.wav",x,48000)
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"out/{n}.wav","-af",f"asetrate={48000*p:.0f},aresample=48000,atempo={tempo/p:.4f},loudnorm=I=-14:TP=-1.5","-ar","48000",f"out/{n}.mp3"],check=True)
    y,_=librosa.load(f"out/{n}.mp3",sr=48000); f=f0(y)
    print(f"{n:18s} {len(y)/48000:5.1f}s goc {r:.1f}am/s tempo x{tempo:.2f} cao do {np.median(f):.0f}Hz len xuong {np.std(12*np.log2(f)):.1f} nua cung ({time.time()-a:.0f}s)",flush=True)
