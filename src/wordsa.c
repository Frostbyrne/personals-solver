// wordsa: solver for short, word-divided, OCR-damaged classical ciphertexts.
// Score = sum quadgram log10 P over plaintext letters + LAMBDA * sum over cipher words of word log10 P
//   word score: exact dictionary hit -> log10 P(w); else 1-substitution neighbour (wildcard table) -> best log10 P - PEN;
//   else OOV floor. Search: parallel tempering (R replicas, geometric temperatures), restarts.
// usage: wordsa quad.f32 words.tsv ct.txt mode(mono|vig|beau) period lambda restarts sweeps seed
//   words.tsv: word<TAB>log10p per line (lowercase a-z). ct.txt: words separated by spaces, letters A-Z/a-z.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <stdint.h>
#define HSZ (1u<<22)
static float Q[26*26*26*26];
typedef struct{uint64_t h; float v;} E; static E *T,*W;   // exact, wildcard tables
static uint64_t fnv(const char*s,int n){uint64_t h=1469598103934665603ULL;for(int i=0;i<n;i++){h^=(unsigned char)s[i];h*=1099511628211ULL;}return h?h:1;}
static void put(E*t,uint64_t h,float v){uint32_t i=h&(HSZ-1);while(t[i].h&&t[i].h!=h)i=(i+1)&(HSZ-1);if(!t[i].h||v>t[i].v){t[i].h=h;t[i].v=v;}}
static int get(E*t,uint64_t h,float*v){uint32_t i=h&(HSZ-1);while(t[i].h){if(t[i].h==h){*v=t[i].v;return 1;}i=(i+1)&(HSZ-1);}return 0;}
static int n,nw,ws[4000],wl[4000],ct[20000],mode,per; static double LAMBDA,OOV,PEN=1.5;
static unsigned long long rs; static inline double U(void){rs^=rs<<13;rs^=rs>>7;rs^=rs<<17;return (rs>>11)*(1.0/9007199254740992.0);}
static void decrypt(const int*k,int*pt){ if(mode==0) for(int i=0;i<n;i++) pt[i]=k[ct[i]];
  else if(mode==1) for(int i=0;i<n;i++) pt[i]=(ct[i]-k[i%per]+26)%26; else for(int i=0;i<n;i++) pt[i]=(k[i%per]-ct[i]+26)%26; }
static double wordscore(const int*pt,int s,int L){ char b[64]; if(L>60) return OOV; for(int i=0;i<L;i++) b[i]='a'+pt[s+i]; float v;
  if(get(T,fnv(b,L),&v)) return v; if(L>=4){ double best=-1e9; for(int i=0;i<L;i++){char c=b[i];b[i]='*'; if(get(W,fnv(b,L),&v)&&v-PEN>best) best=v-PEN; b[i]=c;} if(best>-1e9) return best>OOV?best:OOV; } return OOV; }
static double score(const int*k){ static int pt[20000]; decrypt(k,pt); double s=0;
  for(int i=3;i<n;i++) s+=Q[((pt[i-3]*26+pt[i-2])*26+pt[i-1])*26+pt[i]];
  for(int w=0;w<nw;w++) s+=LAMBDA*wordscore(pt,ws[w],wl[w]); return s; }
int main(int argc,char**argv){
  if(argc<10){fprintf(stderr,"usage\n");return 1;}
  FILE*f=fopen(argv[1],"rb"); if(!f||fread(Q,4,26*26*26*26,f)!=26*26*26*26) return 2; fclose(f);
  T=calloc(HSZ,sizeof(E)); W=calloc(HSZ,sizeof(E)); f=fopen(argv[2],"r"); char line[256]; double minp=0;
  while(fgets(line,sizeof line,f)){ char*tab=strchr(line,'\t'); if(!tab) continue; *tab=0; int L=strlen(line); float v=atof(tab+1); if(v<minp) minp=v;
    put(T,fnv(line,L),v); if(L>=4) for(int i=0;i<L;i++){char c=line[i];line[i]='*';put(W,fnv(line,L),v);line[i]=c;} } fclose(f);
  OOV=minp-1.0;
  f=fopen(argv[3],"r"); int ch,inw=0; while((ch=fgetc(f))!=EOF){ if((ch>='A'&&ch<='Z')||(ch>='a'&&ch<='z')){ if(!inw){ws[nw]=n;wl[nw]=0;nw++;inw=1;} ct[n++]=(ch|32)-'a'; wl[nw-1]++; } else if(ch==' '||ch=='\n') inw=0; } fclose(f);
  mode=!strcmp(argv[4],"mono")?0:!strcmp(argv[4],"vig")?1:2; per=atoi(argv[5]); LAMBDA=atof(argv[6]); int RS=atoi(argv[7]),SW=atoi(argv[8]); rs=strtoull(argv[9],0,10)*2654435761ULL+0x9E3779B97F4A7C15ULL;
  int K=mode?per:26; const int R=8; double Tm[R]; for(int r=0;r<R;r++) Tm[r]=0.15*pow(1.0+3.0*sqrt((n+1)/60.0),(double)r/(R-1))*sqrt(n/40.0+0.5);
  int key[R][26],best[26]; double cur[R],G=-1e300;
  for(int rr=0;rr<RS;rr++){
    for(int r=0;r<R;r++){ if(!mode){for(int i=0;i<26;i++)key[r][i]=i; for(int i=25;i>0;i--){int j=(int)(U()*(i+1));int t=key[r][i];key[r][i]=key[r][j];key[r][j]=t;}} else for(int i=0;i<K;i++) key[r][i]=(int)(U()*26); cur[r]=score(key[r]); }
    for(int sw=0;sw<SW;sw++){
      for(int r=0;r<R;r++) for(int m=0;m<K*4;m++){
        int a=(int)(U()*K),b,old_a=key[r][a],old_b=0; if(!mode){ b=(int)(U()*26); if(a==b) continue; old_b=key[r][b]; key[r][a]=old_b; key[r][b]=old_a; } else { b=-1; key[r][a]=(int)(U()*26); }
        double v=score(key[r]);
        if(v>=cur[r]||U()<exp((v-cur[r])/Tm[r])){ cur[r]=v; if(v>G){G=v; memcpy(best,key[r],sizeof(int)*K);} }
        else { key[r][a]=old_a; if(b>=0&&!mode) key[r][b]=old_b; } }
      for(int r=0;r+1<R;r++){ double d=(cur[r+1]-cur[r])*(1.0/Tm[r]-1.0/Tm[r+1]); if(d>=0||U()<exp(d)){ int t[26]; memcpy(t,key[r],sizeof t); memcpy(key[r],key[r+1],sizeof t); memcpy(key[r+1],t,sizeof t); double c=cur[r]; cur[r]=cur[r+1]; cur[r+1]=c; } }
    }
  }
  int pt[20000]; decrypt(best,pt); printf("%.4f\t%.5f\t",G,G/(n>3?n:1)); int w=0; for(int i=0;i<n;i++){ if(w<nw&&i==ws[w]&&i){putchar(' ');} if(w<nw&&i==ws[w]) w++; putchar('a'+pt[i]); }
  printf("\t"); for(int i=0;i<K;i++) putchar('A'+best[i]); printf("\n"); return 0; }
