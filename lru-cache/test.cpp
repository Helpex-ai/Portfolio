#include <cassert>
#include <thread>
#include <vector>
#include "lru_cache.hpp"

int main() {
    LruCache<int, int> c(2);
    c.put(1, 1); c.put(2, 2);
    assert(c.get(1) == 1);
    c.put(3, 3);
    assert(!c.get(2));
    assert(c.get(3) == 3);

    LruCache<int, int> shared(100);
    std::vector<std::thread> threads;
    for (int t = 0; t < 4; ++t)
        threads.emplace_back([&] {
            for (int i = 0; i < 10000; ++i) { shared.put(i % 200, i); shared.get(i % 50); }
        });
    for (auto& t : threads) t.join();
}
