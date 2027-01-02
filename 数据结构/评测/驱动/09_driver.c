#include "09_heap_adt.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static int check_min_heap(const MinHeap *h, const char *tag) {
    for (int i = 1; i <= h->size / 2; ++i) {
        if (h->data[i] > h->data[2 * i]) {
            printf("FAIL [%s]: parent[%d]=%d > left[%d]=%d\n", tag, i, h->data[i], 2 * i, h->data[2 * i]);
            return 0;
        }
        if (2 * i + 1 <= h->size && h->data[i] > h->data[2 * i + 1]) {
            printf("FAIL [%s]: parent[%d]=%d > right[%d]=%d\n", tag, i, h->data[i], 2 * i + 1, h->data[2 * i + 1]);
            return 0;
        }
    }
    return 1;
}

static int test_insert(void) {
    MinHeap h = {0, 0, NULL};
    heap_init(&h, 5);
    if (h.size != 0 || h.capacity != 5 || h.data == NULL || h.data[0] != INT_MIN) {
        printf("FAIL [init]: invalid size/capacity/sentinel\n");
        free(h.data); return 1;
    }
    int seq[] = {20, 15, 30, 10, 10};
    for (int i = 0; i < 5; ++i) {
        if (heap_insert(&h, seq[i]) != 1) {
            printf("FAIL [insert]: should succeed at %d\n", i);
            free(h.data); return 1;
        }
    }
    if (heap_insert(&h, 5) != 0) {
        printf("FAIL [insert_full]: full heap must return 0\n");
        free(h.data); return 1;
    }
    if (h.size != 5 || h.data[1] != 10 || !check_min_heap(&h, "insert_5")) {
        free(h.data); return 1;
    }
    free(h.data);
    return 0;
}

static int test_delete_min(void) {
    MinHeap h = {0, 0, NULL};
    heap_init(&h, 16);
    int out = 0;
    if (heap_delete_min(&h, &out) != 0) {
        printf("FAIL [del_empty]: empty heap must return 0\n");
        free(h.data); return 1;
    }
    /* Test single-left-child boundary (size 4 -> 3 -> 2 -> 1 -> 0) */
    int seq[] = {10, 20, 12, 15, 18, 9};
    for (int i = 0; i < 6; ++i) heap_insert(&h, seq[i]);
    int exp[] = {9, 10, 12, 15, 18, 20};
    for (int i = 0; i < 6; ++i) {
        if (heap_delete_min(&h, &out) != 1 || out != exp[i]) {
            printf("FAIL [del_%d]: expected %d got %d\n", i, exp[i], out);
            free(h.data); return 1;
        }
        if (!check_min_heap(&h, "after_del")) {
            free(h.data); return 1;
        }
    }
    if (h.size != 0 || heap_delete_min(&h, &out) != 0) {
        printf("FAIL [del_after_empty]: expected size 0\n");
        free(h.data); return 1;
    }
    free(h.data);
    return 0;
}

static int test_build(void) {
    MinHeap h = {0, 0, NULL};
    heap_init(&h, 16);
    int arr[] = {25, 38, 65, 90, 72, 14};
    int exp[] = {14, 38, 25, 90, 72, 65};
    heap_build(&h, arr, 6);
    if (h.size != 6 || !check_min_heap(&h, "build_6")) {
        free(h.data); return 1;
    }
    for (int i = 1; i <= 6; ++i) {
        if (h.data[i] != exp[i - 1]) {
            printf("FAIL [build_6_exact]: idx %d expected %d got %d\n", i, exp[i - 1], h.data[i]);
            free(h.data); return 1;
        }
    }
    free(h.data);

    /* Stress test N = 100000 descending array for O(N) BuildHeap */
    int n = 100000;
    int *big = (int *)malloc((size_t)n * sizeof(int));
    for (int i = 0; i < n; ++i) big[i] = n - i;
    MinHeap hb = {0, 0, NULL};
    heap_init(&hb, n);
    heap_build(&hb, big, n);
    free(big);
    if (hb.size != n || hb.data[1] != 1 || !check_min_heap(&hb, "build_100k")) {
        free(hb.data); return 1;
    }
    int v = 0;
    for (int expected = 1; expected <= 50; ++expected) {
        if (heap_delete_min(&hb, &v) != 1 || v != expected) {
            printf("FAIL [build_100k_pop]: expected %d got %d\n", expected, v);
            free(hb.data); return 1;
        }
    }
    free(hb.data);
    return 0;
}

static int test_decrease_key(void) {
    MinHeap h = {0, 0, NULL};
    heap_init(&h, 16);
    if (h.data == NULL) {
        printf("FAIL [dec_init]: h.data is NULL\n");
        return 1;
    }
    int init_arr[] = {5, 8, 12, 20, 10, 15};
    heap_build(&h, init_arr, 6);
    /* Array is already valid min-heap [5, 8, 12, 20, 10, 15] */
    heap_decrease_key(&h, 4, 18); /* 20 - 18 = 2 -> percolates to root */
    int exp[] = {2, 5, 12, 8, 10, 15};
    for (int i = 1; i <= 6; ++i) {
        if (h.data[i] != exp[i - 1]) {
            printf("FAIL [dec_key]: idx %d expected %d got %d\n", i, exp[i - 1], h.data[i]);
            free(h.data); return 1;
        }
    }
    free(h.data);
    return 0;
}

int main(void) {
    int which;
    if (scanf("%d", &which) != 1) return 1;
    int rc = 0;
    if (which == 1) rc = test_insert();
    else if (which == 2) rc = test_delete_min();
    else if (which == 3) rc = test_build();
    else rc = test_decrease_key();
    if (rc == 0) printf("PASS\n");
    return 0;
}
