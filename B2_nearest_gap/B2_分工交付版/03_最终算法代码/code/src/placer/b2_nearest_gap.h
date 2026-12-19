#pragma once
#include <algorithm>
#include <cfloat>
#include <cmath>
#include <utility>
#include <vector>

namespace b2 {
using Gaps = std::vector<std::pair<double, double>>;

// Input sorted by start. Replace consumed blocks with their complement.
// At most one gap per block, so no unread block can be overwritten.
inline bool make_gaps(Gaps& blocks, double left, double right) {
    size_t used = 0;
    double end = left;
    for (const auto block : blocks) {
        if (end < block.first) blocks[used++] = {end, block.first};
        end = std::max(end, block.second);
    }
    blocks.resize(used);
    return end == right;
}

// Sorted disjoint gaps. Split at the nearest site, not at a potentially off-grid x0.
// On the left, after the first feasible gap, all remaining sites are farther.
inline double nearest_sorted(const Gaps& gaps, double width, double x0,
                             double origin, double step) {
    if (!(width > 0 && step > 0)) return DBL_MAX;
    const double target = std::floor((x0-origin)/step + 0.5);
    auto split = std::upper_bound(gaps.begin(), gaps.end(), origin + step*target,
        [](double x, const Gaps::value_type& gap) { return x < gap.first; });
    double best = DBL_MAX, distance = DBL_MAX;
    for (auto it = split; it != gaps.begin();) {
        --it;
        if (it->second-it->first < width) continue;
        const double hi = std::floor((it->second-width-origin)/step);
        const double lo = std::ceil((it->first-origin)/step);
        if (hi < lo) continue;
        best = origin + step * std::max(lo, std::min(hi,target));
        distance = std::abs(best-x0);
        if (distance == 0) return best;
        break;
    }
    for (auto it = split; it != gaps.end(); ++it) {
        if (it->first-x0 > distance) break;
        if (it->second-it->first < width) continue;
        const double x = origin + step * std::ceil((it->first-origin)/step);
        if (x+width <= it->second) return x-x0 <= distance ? x : best;
    }
    return best;
}
}
