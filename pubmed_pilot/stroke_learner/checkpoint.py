"""Fetch the official Run-30 GPT-2 checkpoint at its immutable revision."""
import hashlib
import json
from pathlib import Path
import subprocess

REVISION = '607a30d783dfa663caf39e06633721c8d4cfcd7e'
DEST = Path('/tmp') / ('senf-gpt2-' + REVISION)
FILES = ('config.json', 'merges.txt', 'tokenizer.json', 'tokenizer_config.json', 'vocab.json', 'model.safetensors')

def main():
    DEST.mkdir(exist_ok=True)
    repo = 'https://huggingface.co/openai-community/gpt2'
    tree = json.loads(subprocess.check_output(['curl', '-fsSL', '--retry', '3', 'https://huggingface.co/api/models/openai-community/gpt2/tree/' + REVISION]))
    metadata = {item['path']:item for item in tree}
    for name in FILES:
        row=metadata[name]; path=DEST/name
        if not path.exists() or path.stat().st_size!=row['size']:
            tmp=path.with_suffix(path.suffix+'.part')
            subprocess.run(['curl','-fsSL','--retry','3','--max-time','600',repo+'/resolve/'+REVISION+'/'+name,'-o',str(tmp)],check=True)
            assert tmp.stat().st_size==row['size'], name
            tmp.replace(path)
        if 'lfs' in row:
            with path.open('rb') as f: assert hashlib.file_digest(f,'sha256').hexdigest()==row['lfs']['oid']
        else:
            content=path.read_bytes()
            assert hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()==row['oid']
    print('Verified GPT-2 checkpoint and tokenizer',REVISION)
if __name__=='__main__':main()
