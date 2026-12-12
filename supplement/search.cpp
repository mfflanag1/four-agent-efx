// Exact, table-independent search for the universal (all prices) allocations.
// Build with c++ -std=c++17 -O3 search.cpp -o search. All input is in main().
#include <algorithm>
#include <array>
#include <iostream>
#include <map>
#include <set>
#include <string>
#include <vector>
using namespace std;
using V=array<int,11>;
using Key=pair<V,int>;
const V mask={0,1,2,3,4,5,6,8,9,10,12};
const string digits="012345689ac";
vector<array<int,16>> perm;
Key canon(V v,int f){
    Key best={v,f};
    for(auto p:perm){
        V w;
        for(int i=0;i<11;i++)w[digits.find("0123456789abcdef"[p[mask[i]]])]=v[i];
        best=min(best,Key{w,p[f]});
    }
    return best;
}
int sum(V v){int n=0;for(auto k:v)n+=k;return n;}
using Piles=array<string,4>;
struct Solve {
    V left;
    int f,small,big;
    int h[4][4]={},total[4]={},required[4]={};
    Piles piles;
    int order[4][11];
    Solve(V v,int force):left(v),f(force),small(sum(v)/4),big((sum(v)+3)/4){
        for(int i=0;i<4;i++){
            int k=0;
            for(int b:{1,0})for(int j=0;j<11;j++)if(((mask[j]>>i)&1)==b){
                order[i][k++]=j;
                if(!b)total[i]+=v[j];
            }
        }
    }
    bool assign(int i,int remain){
        if(i==4)return remain==0;
        for(int s=small;s<=big;s++){
            if(remain-s<(3-i)*small||remain-s>(3-i)*big)continue;
            if(pick(i,s,remain-s,0))return true;
        }
        return false;
    }
    bool pick(int i,int need,int remain,int start){
        if(need==0){
            required[i]=h[i][i]-(!(f&(1<<i)) && h[i][i]==int(piles[i].size()));
            if(h[i][i]+3*required[i]>total[i])return false;
            for(int k=0;k<i;k++)if(h[i][k]<required[i]||h[k][i]<required[k])return false;
            return assign(i+1,remain);
        }
        for(int k=start;k<11;k++){
            int j=order[i][k];
            if(!left[j])continue;
            left[j]--;
            piles[i]+=digits[j];
            for(int t=0;t<4;t++)h[t][i]+=!(mask[j]&(1<<t));
            if(pick(i,need-1,remain,k))return true;
            for(int t=0;t<4;t++)h[t][i]-=!(mask[j]&(1<<t));
            piles[i].pop_back();
            left[j]++;
        }
        return false;
    }
};
set<Key> tried,missed;
bool attempt(Key key){
    if(!tried.insert(key).second)return !missed.count(key);
    auto [v,f]=key;
    Solve z(v,f);
    if(z.assign(0,sum(v))){
        cout<<f;
        for(auto w:z.piles)cout<<" "<<w;
        cout<<"\n";
        return true;
    }
    missed.insert(key);
    return false;
}
int main(){
    ios::sync_with_stdio(false);
    array<int,4> ids={0,1,2,3};
    do{
        array<int,16> p{};
        for(int k=0;k<16;k++)for(int i=0;i<4;i++)if(k&(1<<i))p[k]|=1<<ids[i];
        perm.push_back(p);
    }while(next_permutation(ids.begin(),ids.end()));
    auto uni=[](int s){int f=0;for(int i=1;i<=10;i++)if(s&(1<<i))f|=mask[i];return f;};
    vector<int> fam;
    for(int s=0;s<2048;s+=2){
        bool minimal=true;
        for(int i=1;i<=10;i++)if((s&(1<<i))&&uni(s^(1<<i))==uni(s))minimal=false;
        if(minimal)fam.push_back(s);
    }
    int reps=0,branches=0,small=0,checks=0;
    set<Key> gaps;
    for(int k=0;k<(1<<22);k++){
        V d;
        for(int i=0;i<11;i++)d[i]=(k>>(2*i))&3;
        if(canon(d,15).first!=d)continue;
        ++reps;
        if(sum(d)>=4&&attempt({d,15}))continue;
        if(sum(d)<4)small++;
        branches++;
        for(int s:fam){
            V v=d;
            for(int j=1;j<=10;j++)if(s&(1<<j))v[j]+=4;
            if(sum(v)<4)continue;
            ++checks;
            auto key=canon(v,uni(s));
            if(!attempt(key))gaps.insert(key);
        }
    }
    cerr<<"orbits "<<reps<<" direct "<<reps-branches<<" exceptions "<<branches
        <<" small "<<small<<" families "<<fam.size()<<" checks "<<checks<<"\n";
    cerr<<"universal keys before repair "<<tried.size()-missed.size()<<" gaps "<<gaps.size()<<"\n";
    for(auto [v,f]:gaps){
        cerr<<"gap "<<f<<" ";
        for(int i=0;i<11;i++)cerr<<string(v[i],digits[i]);
        cerr<<'\n';
        // For a round of any third mask retain that round too. Force all rows.
        for(int i=0;i<11;i++)if(!v[i]){
            V w=v;
            w[i]+=4;
            if(!attempt(canon(w,15)))return 1;
        }
    }
    cerr<<"universal keys after repair "<<tried.size()-missed.size()<<"\n";
    return 0;
}
