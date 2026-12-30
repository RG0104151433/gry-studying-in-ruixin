/*
 * M4 题目 08（harness 模式）：AVL 树四种旋转、插入与平衡校验 ADT
 * 对应课件：041-tree.pptx（第 74–127 页）+ Weiss §4.4
 *
 * 【结构体定义（与 08_avl_adt.h 一致，直接对照字段名使用）】
 * typedef struct AvlNode {
 *     int key;
 *     struct AvlNode *left;
 *     struct AvlNode *right;
 *     int height;   // 课件口径：叶子 = 0，空子树 NULL 高度 = -1
 * } AvlNode;
 *
 * 【任务说明（只写核心函数，不要写 main()）】
 * 1. avl_height(p)：
 *    O(1) 返回节点高度：p == NULL 返回 -1，否则返回 p->height。
 *
 * 2. rotate_right(f)：
 *    对应课件 Case 1 (LL) 的 SingleRotateWithLeft（右单旋：左孩子 b 上位，b->right 过继给 f->left）；
 *    先更新 f->height，再更新 b->height，返回新子树根 b。
 *
 * 3. rotate_left(f)：
 *    对应课件 Case 4 (RR) 的 SingleRotateWithRight（左单旋：右孩子 r 上位，r->left 过继给 f->right）；
 *    先更新 f->height，再更新 r->height，返回新子树根 r。
 *
 * 4. avl_insert(root, key)：
 *    向 AVL 树插入 key（重复键忽略），按 LL / LR / RR / RL 触发对应单旋或双旋并更新 height，
 *    返回更新后的子树根指针。
 *
 * 5. is_avl_balanced(root)：
 *    验证以 root 为根的树是否同时满足：① 严格 BST 有序性（无跨层违例/无重复键）；
 *    ② 每个节点真实左右子树高度差 |h_L - h_R| <= 1。满足返回 1，否则返回 0（空树返回 1）。
 *
 * 【评测方式】
 * 按 Ctrl+Shift+B 一键运行 ../评测/judge.py 联合驱动评测。
 */

#include "08_avl_adt.h"
#include <limits.h>
#include <stdlib.h>

int avl_height(const AvlNode *p) {
    /* TODO: p == NULL 返回 -1，否则返回 p->height */
    return -1;
}

AvlNode *rotate_right(AvlNode *f) {
    /* TODO: LL 单旋（SingleRotateWithLeft），注意先更新 f 再更新新根高度 */
    return f;
}

AvlNode *rotate_left(AvlNode *f) {
    /* TODO: RR 单旋（SingleRotateWithRight），注意先更新 f 再更新新根高度 */
    return f;
}

AvlNode *avl_insert(AvlNode *root, int key) {
    /* TODO: 递归插入 + LL/LR/RR/RL 四种失衡修复 + 更新 height */
    return root;
}

int is_avl_balanced(const AvlNode *root) {
    /* TODO: 校验严格 BST 有序性 + 任意节点 |h_L - h_R| <= 1（空树返回 1） */
    return 0;
}
