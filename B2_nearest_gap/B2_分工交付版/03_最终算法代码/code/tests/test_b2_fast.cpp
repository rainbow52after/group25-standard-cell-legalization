#include "../src/placer/b2_nearest_gap.h"
#include <random>
#include <cassert>
#include <iostream>
int main() {
    b2::Gaps occupiedRows{{0,10},{0,10},{30,60},{50,70},{90,100},{90,100}};
    assert(b2::make_gaps(occupiedRows,0,100));
    assert((occupiedRows==b2::Gaps{{10,30},{70,90}}));
    const double x=b2::nearest_sorted(occupiedRows,10,20,0,1);
    assert(x==20);
    std::cout<<"Two-row example: B0 rule x="<<occupiedRows.back().second-10
             <<", B2 x="<<x<<std::endl;
    assert(b2::nearest_sorted({{11,15}},4,12,0,2)==DBL_MAX);
    assert(b2::nearest_sorted({{11,15}},4,12,1,2)==11);
    assert(b2::nearest_sorted({},4,12,0,2)==DBL_MAX);
    std::mt19937 gen(25);
    for (int t=0; t<100000; ++t) {
        b2::Gaps blocks{{-50,-50},{150,150}};
        bool occupied[200] = {};
        int count=gen()%40;
        for(int i=0;i<count;++i) {
            int a=gen()%200, b=std::min(200,a+1+int(gen()%20));
            blocks.emplace_back(a-50,b-50);
            std::fill(occupied+a,occupied+b,true);
        }
        std::sort(blocks.begin(),blocks.end());
        assert(b2::make_gaps(blocks,-50,150));
        b2::Gaps expected;
        for(int i=0;i<200;) {
            if(occupied[i]) {++i;continue;}
            int a=i;
            while(i<200 && !occupied[i]) ++i;
            expected.emplace_back(a-50,i-50);
        }
        assert(expected==blocks);
        double w=1+gen()%25, x=int(gen()%500)/2.0-80, o=int(gen()%20)-10, s=1+gen()%10;
        double ref=DBL_MAX;
        for (double site=o-61*s; site<=150; site+=s)
            for (auto gap:expected)
                if (site>=gap.first && site+w<=gap.second &&
                    std::abs(site-x)<=std::abs(ref-x)) ref=site;
        assert(b2::nearest_sorted(blocks,w,x,o,s)==ref);
    }
    assert(b2::nearest_sorted({{0,10},{14,24}},4,10,0,1)==14);
    assert(b2::nearest_sorted({{-34,-32},{-31,-8}},2,-29.5,6,10)==-34);
    std::cout<<"100000 gap and selection comparisons + tie and off-grid tests passed\n";
}
