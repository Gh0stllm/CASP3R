// Fit at most 255 reusable signed adjustments to a matrix's rare coefficients.
// All arithmetic is on the exact signed Q45 integers.
#include <algorithm>
#include <cstdint>
#include <vector>
#include <unordered_map>
using namespace std;
struct Bin {
    int64_t delta;
    int64_t score;
    vector<pair<int,int>> members;
};
extern "C" int cover(int n, int common, const int64_t *values, const int64_t *counts,
                     int64_t *offsets, uint16_t *anchors, uint16_t *corrections){
    // values[0] is zero. 1..common are the directly encodable weights.
    vector<pair<int64_t,int>> hot;
    for(int i=0;i<=common;i++)hot.push_back({values[i],i});
    sort(hot.begin(),hot.end());
    unordered_map<int64_t,int> ids;
    vector<Bin> bins;
    vector<vector<int>> edges(n);
    for(int j=common+1;j<n;j++){
        int64_t x=values[j];
        auto add=[&](int k){
            int64_t d=x-values[k];
            auto it=ids.emplace(d,(int)bins.size());
            if(it.second)bins.push_back({d,0,{}});
            int idx=it.first->second;
            if(!bins[idx].members.empty() && bins[idx].members.back().first==j)return;
            bins[idx].members.push_back({j,k});
            bins[idx].score+=counts[j];
            edges[j].push_back(idx);
        };
        // Search on either side of the gap near zero as well as near each tail.
        int foot=lower_bound(hot.begin(),hot.end(),make_pair(x,-1))-hot.begin();
        int mid=lower_bound(hot.begin(),hot.end(),make_pair(int64_t(0),-1))-hot.begin();
        for(int k=max(0,foot-48);k<min(common+1,foot+49);k++)add(hot[k].second);
        if(foot!=mid && foot!=mid+1)
            for(int k=max(0,mid-24);k<min(common+1,mid+25);k++)add(hot[k].second);
        add(0);
    }
    vector<int> useful;
    for(int k=0;k<(int)bins.size();k++)
        if(bins[k].members.size()>1 || bins[k].members.front().second==0)useful.push_back(k);
    for(int step=1;step<=255;step++){
        int selected=-1;
        int64_t best=0;
        for(int k:useful) if(bins[k].score>best){selected=k;best=bins[k].score;}
        if(selected<0)return step-1;
        auto &bin=bins[selected];
        offsets[step]=bin.delta;
        for(auto [j,k]:bin.members) if(!corrections[j]){
            anchors[j]=k;
            corrections[j]=step;
            for(int idx:edges[j])bins[idx].score-=counts[j];
        }
    }
    return 255;
}
