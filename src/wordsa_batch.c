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

static int best_key[26]; static double best_score;
static void search(int RS,int SW){
  int K=mode?per:26; const int R=8; double Tm[R]; for(int r=0;r<R;r++) Tm[r]=0.15*pow(1.0+3.0*sqrt((n+1)/60.0),(double)r/(R-1))*sqrt(n/40.0+0.5);
  int key[R][26]; double cur[R],G=-1e300;
  for(int rr=0;rr<RS;rr++){
    for(int r=0;r<R;r++){ if(!mode){for(int i=0;i<26;i++)key[r][i]=i; for(int i=25;i>0;i--){int j=(int)(U()*(i+1));int t=key[r][i];key[r][i]=key[r][j];key[r][j]=t;}} else for(int i=0;i<K;i++) key[r][i]=(int)(U()*26); cur[r]=score(key[r]); }
    for(int sw=0;sw<SW;sw++){
      for(int r=0;r<R;r++) for(int m=0;m<K*4;m++){
        int a=(int)(U()*K),b,old_a=key[r][a],old_b=0; if(!mode){ b=(int)(U()*26); if(a==b) continue; old_b=key[r][b]; key[r][a]=old_b; key[r][b]=old_a; } else { b=-1; key[r][a]=(int)(U()*26); }
        double v=score(key[r]);
        if(v>=cur[r]||U()<exp((v-cur[r])/Tm[r])){ cur[r]=v; if(v>G){G=v; memcpy(best_key,key[r],sizeof(int)*K);} }
        else { key[r][a]=old_a; if(b>=0&&!mode) key[r][b]=old_b; } }
      for(int r=0;r+1<R;r++){ double d=(cur[r+1]-cur[r])*(1.0/Tm[r]-1.0/Tm[r+1]); if(d>=0||U()<exp(d)){ int t[26]; memcpy(t,key[r],sizeof t); memcpy(key[r],key[r+1],sizeof t); memcpy(key[r+1],t,sizeof t); double c=cur[r]; cur[r]=cur[r+1]; cur[r+1]=c; } }
    }
  }
  best_score=G;
}
static int parse_ct(const char*s){ n=0;nw=0;int inw=0; for(;*s;s++){ int ch=*s; if((ch>='A'&&ch<='Z')||(ch>='a'&&ch<='z')){ if(!inw){ws[nw]=n;wl[nw]=0;nw++;inw=1;} if(n<19999){ct[n++]=(ch|32)-'a'; wl[nw-1]++;} } else inw=0; } return n; }
static double dict_rate(const int*k){ static int pt[20000]; decrypt(k,pt); int big=0,hit=0; char b[64]; float v;
  for(int w=0;w<nw;w++){ if(wl[w]<3||wl[w]>60) continue; big++; for(int i=0;i<wl[w];i++) b[i]='a'+pt[ws[w]+i]; if(get(T,fnv(b,wl[w]),&v)) hit++; } return big?(double)hit/big:0; }
// batch: wordsa_batch quad words lambda pen effort maxper seed  < lines "id<TAB>ciphertext"  > "id<TAB>family<TAB>score<TAB>sel<TAB>dictrate<TAB>pt<TAB>key"
int main(int argc,char**argv){
  FILE*f=fopen(argv[1],"rb"); if(!f||fread(Q,4,26*26*26*26,f)!=26*26*26*26) return 2; fclose(f);
  T=calloc(HSZ,sizeof(E)); W=calloc(HSZ,sizeof(E)); f=fopen(argv[2],"r"); char line[256]; double minp=0;
  while(fgets(line,sizeof line,f)){ char*tab=strchr(line,'\t'); if(!tab) continue; *tab=0; int L=strlen(line); float v=atof(tab+1); if(v<minp) minp=v;
    put(T,fnv(line,L),v); if(L>=4) for(int i=0;i<L;i++){char c=line[i];line[i]='*';put(W,fnv(line,L),v);line[i]=c;} } fclose(f);
  OOV=minp-1.0; LAMBDA=atof(argv[3]); double PENP=atof(argv[4]), eff=atof(argv[5]); int MAXP=atoi(argv[6]); unsigned long long seed=strtoull(argv[7],0,10);
  static char buf[200000];
  while(fgets(buf,sizeof buf,stdin)){
    char*tab=strchr(buf,'\t'); if(!tab) continue; *tab=0; char*id=buf; if(parse_ct(tab+1)<12){ printf("%s\tnone\n",id); fflush(stdout); continue; }
    rs=seed*2654435761ULL+0x9E3779B97F4A7C15ULL;
    int bk[26],bm=0,bp=0; double bsel=-1e300,bsc=0;
    for(int fam=0;fam<3;fam++) for(int p=(fam?1:0);p<=(fam?MAXP:0);p++){
      if(fam&&n<5*p) break; mode=fam; per=p;
      int RS= fam? (int)(2*eff>1?2*eff:1) : (int)(4*eff>1?4*eff:1); int SW= fam? (int)(300*eff) : (int)(600*eff);
      search(RS,SW); double sel=best_score-PENP*(fam?p:26);
      if(sel>bsel){ bsel=sel; bsc=best_score; bm=fam; bp=p; memcpy(bk,best_key,sizeof bk); } }
    mode=bm; per=bp; int pt[20000]; decrypt(bk,pt);
    printf("%s\t%s%d\t%.4f\t%.4f\t%.3f\t",id,bm==0?"mono":bm==1?"vig":"beau",bp,bsc,bsel,dict_rate(bk));
    int w=0; for(int i=0;i<n;i++){ if(w<nw&&i==ws[w]){ if(i) putchar(' '); w++; } putchar('a'+pt[i]); }
    printf("\t"); for(int i=0;i<(bm?bp:26);i++) putchar('A'+bk[i]); printf("\n"); fflush(stdout);
  }
  return 0; }
