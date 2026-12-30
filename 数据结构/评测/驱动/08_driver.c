#include "08_avl_adt.h"
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>

static void free_avl(AvlNode *t) {
    if (!t) return;
    free_avl(t->left);
    free_avl(t->right);
    free(t);
}

static AvlNode *mk(int k, AvlNode *l, AvlNode *r, int h) {
    AvlNode *p = (AvlNode *)malloc(sizeof(AvlNode));
    if (!p) exit(2);
    p->key = k; p->left = l; p->right = r; p->height = h;
    return p;
}

static int verify_node(const AvlNode *t, long long lo, long long hi, int *out_h, int *cnt) {
    if (!t) { *out_h = -1; return 1; }
    if ((long long)t->key <= lo || (long long)t->key >= hi) return 0;
    int hl = -1, hr = -1;
    if (!verify_node(t->left, lo, t->key, &hl, cnt)) return 0;
    if (!verify_node(t->right, t->key, hi, &hr, cnt)) return 0;
    int expect_h = (hl > hr ? hl : hr) + 1;
    if (t->height != expect_h) return 0;
    if (hl - hr > 1 || hr - hl > 1) return 0;
    *out_h = expect_h;
    (*cnt)++;
    return 1;
}

static int check_full_avl(const AvlNode *t, int expected_cnt, const char *tag) {
    int h = -1, cnt = 0;
    if (!verify_node(t, (long long)INT_MIN - 1LL, (long long)INT_MAX + 1LL, &h, &cnt)) {
        printf("FAIL [%s]: violated BST order, |BF|<=1, or stored height\n", tag);
        return 0;
    }
    if (cnt != expected_cnt) {
        printf("FAIL [%s]: expected %d nodes got %d\n", tag, expected_cnt, cnt);
        return 0;
    }
    return 1;
}

static int test_single_rotations(void) {
    /* LL: 30, 20, 10 -> root 20 */
    AvlNode *t1 = NULL;
    t1 = avl_insert(t1, 30);
    t1 = avl_insert(t1, 20);
    t1 = avl_insert(t1, 10);
    if (!check_full_avl(t1, 3, "LL") || t1->key != 20 || t1->height != 1) {
        printf("FAIL [LL]: root expected 20(h=1)\n");
        free_avl(t1); return 1;
    }
    free_avl(t1);

    /* RR: 10, 20, 30 -> root 20 */
    AvlNode *t2 = NULL;
    t2 = avl_insert(t2, 10);
    t2 = avl_insert(t2, 20);
    t2 = avl_insert(t2, 30);
    if (!check_full_avl(t2, 3, "RR") || t2->key != 20 || t2->height != 1) {
        printf("FAIL [RR]: root expected 20(h=1)\n");
        free_avl(t2); return 1;
    }
    free_avl(t2);
    return 0;
}

static int test_double_rotations(void) {
    /* LR: 30, 10, 20 -> root 20 */
    AvlNode *t1 = NULL;
    t1 = avl_insert(t1, 30);
    t1 = avl_insert(t1, 10);
    t1 = avl_insert(t1, 20);
    if (!check_full_avl(t1, 3, "LR") || t1->key != 20 || t1->height != 1) {
        printf("FAIL [LR]: root expected 20(h=1)\n");
        free_avl(t1); return 1;
    }
    free_avl(t1);

    /* RL: 10, 30, 20 -> root 20 */
    AvlNode *t2 = NULL;
    t2 = avl_insert(t2, 10);
    t2 = avl_insert(t2, 30);
    t2 = avl_insert(t2, 20);
    if (!check_full_avl(t2, 3, "RL") || t2->key != 20 || t2->height != 1) {
        printf("FAIL [RL]: root expected 20(h=1)\n");
        free_avl(t2); return 1;
    }
    free_avl(t2);
    return 0;
}

static int test_mixed_and_stress(void) {
    /* Mixed 7 keys hitting LL, LR, RR, RL -> perfect tree rooted at 28 */
    int seq[] = {30, 20, 10, 25, 28, 40, 35, 28, 10};
    AvlNode *t = NULL;
    for (int i = 0; i < 9; ++i) t = avl_insert(t, seq[i]);
    if (!check_full_avl(t, 7, "mixed_7") || t->key != 28 || t->height != 2) {
        printf("FAIL [mixed_7]: expected root 28(h=2)\n");
        free_avl(t); return 1;
    }
    free_avl(t);

    /* Ascending 1..100 stress test (would skew BST to h=99, AVL must stay h<=8) */
    AvlNode *s = NULL;
    for (int i = 1; i <= 100; ++i) s = avl_insert(s, i);
    if (!check_full_avl(s, 100, "asc_100") || s->height > 8) {
        printf("FAIL [asc_100]: height %d exceeds AVL bound\n", s ? s->height : -1);
        free_avl(s); return 1;
    }
    free_avl(s);
    return 0;
}

static int test_is_balanced(void) {
    if (is_avl_balanced(NULL) != 1) {
        printf("FAIL [bal_empty]: empty tree must return 1\n");
        return 1;
    }
    AvlNode *ok = mk(20, mk(10, NULL, NULL, 0), mk(30, NULL, NULL, 0), 1);
    if (is_avl_balanced(ok) != 1) {
        printf("FAIL [bal_valid]: valid AVL returned 0\n");
        free_avl(ok); return 1;
    }
    free_avl(ok);

    /* Unbalanced |BF|=2 */
    AvlNode *bad_bf = mk(30, mk(20, mk(10, NULL, NULL, 0), NULL, 1), NULL, 2);
    if (is_avl_balanced(bad_bf) != 0) {
        printf("FAIL [bal_unbalanced]: |BF|=2 tree returned 1\n");
        free_avl(bad_bf); return 1;
    }
    free_avl(bad_bf);

    /* Balanced shape but violates BST order (25 in left subtree of 20) */
    AvlNode *bad_bst = mk(20, mk(10, NULL, mk(25, NULL, NULL, 0), 1), mk(30, NULL, NULL, 0), 2);
    if (is_avl_balanced(bad_bst) != 0) {
        printf("FAIL [bal_bad_bst]: non-BST tree returned 1\n");
        free_avl(bad_bst); return 1;
    }
    free_avl(bad_bst);
    return 0;
}

int main(void) {
    int which;
    if (scanf("%d", &which) != 1) return 1;
    int rc = 0;
    if (which == 1) rc = test_single_rotations();
    else if (which == 2) rc = test_double_rotations();
    else if (which == 3) rc = test_mixed_and_stress();
    else rc = test_is_balanced();
    if (rc == 0) printf("PASS\n");
    return 0;
}
