#ifndef M4_AVL_ADT_H
#define M4_AVL_ADT_H

typedef struct AvlNode {
    int key;
    struct AvlNode *left;
    struct AvlNode *right;
    int height; /* 课件口径：叶子 = 0，空节点 height = -1 */
} AvlNode;

int avl_height(const AvlNode *p);
AvlNode *rotate_right(AvlNode *f);
AvlNode *rotate_left(AvlNode *f);
AvlNode *avl_insert(AvlNode *root, int key);
int is_avl_balanced(const AvlNode *root);

#endif
