#ifndef M5_HEAP_ADT_H
#define M5_HEAP_ADT_H

typedef struct MinHeap {
    int capacity;
    int size;
    int *data; /* 1-based 数组：data[0] = INT_MIN 哨兵，有效元素在 data[1..size] */
} MinHeap;

void heap_init(MinHeap *h, int capacity);
int heap_insert(MinHeap *h, int x);
int heap_delete_min(MinHeap *h, int *out);
void heap_build(MinHeap *h, const int *arr, int n);
void heap_decrease_key(MinHeap *h, int pos, int delta);

#endif
