/*
 * M5 题目 09（harness 模式）：1-based 二叉小顶堆（Min-Heap）与优先队列 ADT
 * 对应课件：06-heap.pptx（第 13–25 页）+ 本校十年期末真题
 *
 * 【结构体定义（与 09_heap_adt.h 一致，直接对照字段名使用）】
 * typedef struct MinHeap {
 *     int capacity;
 *     int size;
 *     int *data;   // 1-based 数组：data[0] = INT_MIN 为哨兵，有效元素在 data[1..size]
 * } MinHeap;
 *
 * 【任务说明（只写核心函数，不要写 main()）】
 * 1. heap_init(h, capacity)：
 *    动态分配 capacity + 1 个 int 存入 h->data，设 h->capacity = capacity，
 *    h->size = 0，并在哨兵位设置 h->data[0] = INT_MIN。
 *
 * 2. heap_insert(h, x)：
 *    若堆满（h->size == h->capacity）返回 0；
 *    否则使用“挖洞上滤 + data[0] 哨兵”插入 x 并返回 1。
 *
 * 3. heap_delete_min(h, out)：
 *    若堆空（h->size == 0）返回 0；
 *    否则将最小值 h->data[1] 写入 *out，用末尾元素做“挖洞下滤”（注意单左孩子边界！）并返回 1。
 *
 * 4. heap_build(h, arr, n)：
 *    将 0-based 数组 arr[0..n-1] 原样拷入 h->data[1..n]（假设 n <= h->capacity），设 h->size = n，
 *    然后用 Floyd 线性建堆算法从 i = n / 2 倒着下滤到 1（O(N) 最坏时间，10 万数据不可超时）。
 *
 * 5. heap_decrease_key(h, pos, delta)：
 *    将 1-based 下标 pos（1 <= pos <= h->size）处的值减去正数 delta，并上滤恢复小顶堆性质。
 *
 * 【评测方式】
 * 按 Ctrl+Shift+B 一键运行 ../评测/judge.py 联合驱动评测。
 */

#include "09_heap_adt.h"
#include <limits.h>
#include <stdlib.h>

void heap_init(MinHeap *h, int capacity) {
    /* TODO: 分配 capacity + 1 个 int，初始化 size=0 与哨兵 data[0]=INT_MIN */
}

int heap_insert(MinHeap *h, int x) {
    /* TODO: 堆满返回 0；否则挖洞上滤插入 x 并返回 1 */
    return 0;
}

int heap_delete_min(MinHeap *h, int *out) {
    /* TODO: 堆空返回 0；否则弹出最小值写入 *out，下滤恢复堆序并返回 1 */
    return 0;
}

void heap_build(MinHeap *h, const int *arr, int n) {
    /* TODO: 拷入 data[1..n] 后从 i = n / 2 倒着下滤到 1（线性建堆） */
}

void heap_decrease_key(MinHeap *h, int pos, int delta) {
    /* TODO: h->data[pos] -= delta 后上滤恢复堆序 */
}
