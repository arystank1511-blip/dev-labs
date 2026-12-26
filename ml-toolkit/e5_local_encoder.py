"""Encode id,text JSONL with local multilingual-E5 ONNX weights, no API.

Uses query:/passage: prefixes, attention-mask mean pooling and L2
normalization. Files must already exist locally; no automatic model downloads.
Install optional dependencies onnxruntime, tokenizers, numpy to use the CLI.
"""
import argparse
import json
import math


def prepare(rows,role):
    if role not in ("query","passage"):raise ValueError("query or passage role required")
    out=[];seen=set()
    for r in rows:
        key,text=r.get("id"),r.get("text")
        if not isinstance(key,str) or not key.strip() or key in seen or not isinstance(text,str) or not text.strip():
            raise ValueError("unique nonempty IDs and texts required")
        seen.add(key);out.append((key,role+": "+text))
    if not out:raise ValueError("no texts")
    return out


def pool(hidden,mask):
    if len(hidden)!=len(mask) or not len(mask) or not all(x in (0,1) for x in mask):
        raise ValueError("hidden state and binary mask alignment required")
    valid=[v for v,m in zip(hidden,mask) if m]
    if not valid or not len(valid[0]) or any(len(v)!=len(valid[0]) for v in hidden):
        raise ValueError("empty or inconsistent hidden state")
    vec=[math.fsum(float(v[i]) for v in valid)/len(valid) for i in range(len(valid[0]))]
    if any(not math.isfinite(x) for x in vec):raise ValueError("nonfinite pooled vector")
    norm=math.hypot(*vec)
    if not norm or not math.isfinite(norm):raise ValueError("pooled vector has invalid norm")
    return [x/norm for x in vec]


def encode(rows,role,model_path,tokenizer_path,batch_size=16,max_tokens=512,threads=2):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer
    if any(type(x) is not int or x<1 for x in (batch_size,max_tokens,threads)) or max_tokens>512:
        raise ValueError("positive parameters and max_tokens <= 512 required")
    prepared=prepare(rows,role)
    t=Tokenizer.from_file(str(tokenizer_path))
    pad=t.token_to_id("<pad>")
    if pad is None:raise ValueError("tokenizer must define <pad>")
    t.enable_truncation(max_length=max_tokens)
    t.enable_padding(pad_id=pad,pad_token="<pad>")
    opts=ort.SessionOptions();opts.intra_op_num_threads=threads
    session=ort.InferenceSession(str(model_path),sess_options=opts,providers=["CPUExecutionProvider"])
    input_names={i.name for i in session.get_inputs()}
    if input_names not in ({"input_ids","attention_mask"},{"input_ids","attention_mask","token_type_ids"}):
        raise ValueError("unexpected model input contract")
    if "last_hidden_state" not in {o.name for o in session.get_outputs()}:raise ValueError("missing hidden state")
    out=[]
    for start in range(0,len(prepared),batch_size):
        batch=prepared[start:start+batch_size]
        tokens=t.encode_batch([s for _,s in batch])
        mask=np.asarray([x.attention_mask for x in tokens],dtype=np.int64)
        feed={"input_ids":np.asarray([x.ids for x in tokens],dtype=np.int64),"attention_mask":mask}
        if "token_type_ids" in input_names:feed["token_type_ids"]=np.asarray([x.type_ids for x in tokens],dtype=np.int64)
        hidden=session.run(["last_hidden_state"],feed)[0]
        if hidden.ndim!=3 or hidden.shape[:2]!=mask.shape or hidden.shape[2]!=384:
            raise ValueError("unexpected multilingual-E5-small output shape")
        for (key,_),h,m in zip(batch,hidden,mask):
            out.append(dict(id=key,vector=pool(h,m),tokens=int(m.sum())))
    return out


def read(path):
    with open(path,encoding="utf-8") as f:return [json.loads(l) for l in f if l.strip()]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows");p.add_argument("--role",choices=("query","passage"),required=True)
    p.add_argument("--model",required=True);p.add_argument("--tokenizer",required=True)
    p.add_argument("--batch-size",type=int,default=16);p.add_argument("--max-tokens",type=int,default=512)
    p.add_argument("--threads",type=int,default=2);a=p.parse_args()
    try:r=encode(read(a.rows),a.role,a.model,a.tokenizer,a.batch_size,a.max_tokens,a.threads)
    except (OSError,ValueError,AttributeError,ImportError,RuntimeError) as e:p.exit(2,f"{e}\n")
    for row in r:print(json.dumps(row,ensure_ascii=False,allow_nan=False))


if __name__=="__main__":main()
