s=open('_dran2.sh',encoding='utf-8').read().split(chr(10)); i=next(k for k,l in enumerate(s) if l.startswith('while ['))
s[i]='''T=0   # weiter, sobald die Tauben ihren Block hatten und die Sperre wieder frei ist, spaetestens 04:42
while [ "$(date +%H%M)" -lt 0442 ]; do W=$(bash _lock.sh wer editor); case "$W" in tauben*|ue-tauben*) T=1;; frei) [ $T = 1 ] && break;; esac; sleep 12; done'''
open('_dran2.sh','w',encoding='utf-8',newline=chr(10)).write(chr(10).join(s))
