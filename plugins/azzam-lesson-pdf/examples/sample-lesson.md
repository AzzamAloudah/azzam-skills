# CS101 Module 3: Memory basics (sample slides, invented for testing)

## Slide 1: Contents
1. Why memory has levels
2. Cache
3. Hit ratio

## Slide 2: Why memory has levels
- Fast memory is expensive, cheap memory is slow
- The memory hierarchy has four levels here: registers, cache, main memory, disk
- Each level down is larger and slower

## Slide 3: Cache
- Cache: a small fast memory between the processor and main memory
- Hit: the data is found in the cache
- Miss: the data is not in the cache and is fetched from main memory

## Slide 4: Hit ratio
- Hit ratio = hits / total accesses
- Example: 90 hits in 100 accesses gives 0.9
- Average time = hit ratio x cache time + (1 - hit ratio) x memory time
- With cache time 10 ns and memory time 100 ns: 0.9 x 10 + 0.1 x 100 = 19 ns
