# M4 骨架卡：AVL 树、B-Tree 与 B+ Tree（Balanced Search Trees & Disk Indices）

> **真值来源**：`041-tree.pptx` §4–§5（第 70–236 页）+ `B+ Tree V2 Daniel.pdf`（p.6–8，课件 p.210 显式指定）+ Weiss 第 4 章 §4.4, §4.7  
> **阅读方式（新版“先理解、后速查”认知结构）**：顺着下面 **4 个因果演进单元**从上往下读，每个单元“先看图 + 就地记词 $\to$ 再看一般写法与边界代码 $\to$ 当场排雷”；**全章英文大词表、公式汇总与 PPT 逐页覆盖校验表统一放在文末附录**，供考前 3 分钟速查。

```text
【本章因果地图】
M3 BST 有序插入退化成斜树 O(N)
   │
   ▼  怎么在内存里把高度锁死在 O(log N)？
[单元 1] AVL 树定义、平衡因子 BF 与斐波那契高度界（h <= 1.44 log2 n）
   │
   ▼  插入/删除破坏平衡时，怎么用 O(1) 指针重连修好？
[单元 2] AVL 四种旋转（LL / RR 单旋，LR / RL 双旋）+ 插入与删除代码
   │
   ▼  内存装不下 10^9 条数据，放磁盘上每读 1 个节点要 10ms（寻道 29 次 = 290ms 太慢！）
[单元 3] 磁盘块（4 KiB Block）视角与多路平衡搜索树 B-Tree（分裂/借位/合并）
   │
   ▼  内部节点存记录导致分叉数骤降（512路 -> 38路），且范围查询麻烦！
[单元 4] B+ Tree（数据全下沉叶子 + 叶子链表，考场大题核心）与 B* Tree
```

---

## 单元 1 · AVL 树：定义、平衡因子与为什么高度必为 $O(\log N)$（`041` p.70–86, 151–153）

### 1.1 痛点与直觉
M3 的 BST 如果按 `1, 2, 3, 4, 5` 顺序插入，会退化成单链（$h = N - 1$，查找变 $O(N)$）。1962 年 Adelson-Velskii 和 Landis 提出 **AVL Tree（平衡二叉搜索树）**：**允许左右子树高度差至多为 1**，既不像完全二叉树那样死板难维护，又能把树高严格锁死在 $O(\log N)$。

### 1.2 一图锚定概念 + 本节英文词
```text
合法 AVL 树（每个节点旁标 [Height | BF=hL-hR]）：     非法示例（节点 5 失衡！）：
        7  [h=2 | BF= 0]                                   5  [h=2 | BF=+2]  <-- |BF|>1!
       / \                                                / \
   [1]2   8[0]   (BF(2)=0-1=-1, BF(8)=-1-(-1)=0)         2   NULL (hR=-1)
     / \                                                /
 [0]1   4[0]     (叶子 h=0, 空子树 NULL h=-1)          1  (h=0)
```
- **Height-Balanced（高度平衡）**：空树平衡（**`height(empty) = -1`**）；非空树平衡当且仅当左右子树都平衡且 $|h_L - h_R| \le 1$。
- **Balance Factor（平衡因子 `BF`）**：$\text{BF}(\text{node}) = h_L - h_R \in \{-1, 0, +1\}$（一旦变成 $+2$ 或 $-2$ 就触发旋转）。
- **节点自带 `int Height` 字段（`041` p.85–86）**：若不存 `Height` 而每次递归求树高，求一次 `height()` 要 $O(n)$；结构体里存 `Height` 后 `Height(P)` 只需 **$O(1)$**！

```c
typedef struct AvlNode {
    int Element;
    struct AvlNode *Left;
    struct AvlNode *Right;
    int Height;                      /* 叶子 = 0，空指针通过辅助函数返回 -1 */
} AvlNode, *AvlTree, *Position;

static int Height(Position P) {
    return (P == NULL) ? -1 : P->Height;   /* O(1)！严守课件空树高度 = -1 口径 */
}
```

### 1.3 为什么高度必为 $O(\log N)$？（斐波那契下界推导，高频考题！`041` p.78–83）
设高度为 $h$ 的 AVL 树**最少**需要 $F(h)$ 个节点（最“瘦”的合法 AVL 树 = 一侧是高 $h-1$ 的最瘦树 + 另一侧是高 $h-2$ 的最瘦树 + 1 个根）：
- 初值（课件 0-based 树高）：$F(0) = 1$，$F(1) = 2$，$F(2) = 4$；
- 递推式：
  $$F(h) = F(h-1) + F(h-2) + 1 \quad (h \ge 2)$$
- **凑项技巧**：两边同时 $+1$，得 $\big(F(h)+1\big) = \big(F(h-1)+1\big) + \big(F(h-2)+1\big)$，即 **$F(h)+1$ 恰好是斐波那契数列**（$2, 3, 5, 8, 13, 21, \dots$）！
  - 速记前几项（常考选择题）：$F(0)=1,\; F(1)=2,\; F(2)=4,\; F(3)=7,\; F(4)=12,\; F(5)=20$。
- **黄金比例高度上界**（$\phi = \frac{1+\sqrt{5}}{2} \approx 1.618$）：
  $$h \le 1.4404 \log_2(n + 1) - 1.3277 = O(\log n)$$
- **底层内存视角（AVL 树能用数组存吗？`041` p.151–153）**：最坏高度 $1.44 \log_2 n$ 对应完全数组大小约 $2^{1.44 \log_2 n} \approx 0.7968\,n^{1.44} = O(n^{1.44})$——虽优于一般斜树的 $O(2^n)$，但仍远不如链表存储的 $\Theta(n)$。

---

## 单元 2 · AVL 四种旋转（LL / RR / LR / RL）与插删代码（`041` p.87–150）

### 2.1 插入失衡定位铁律（`041` p.92–96）
插入新节点后，只有**从插入点回到根的路径上**的祖先高度可能 $+1$。找出路径上**最低（最深、离插入点最近）的失衡节点 $\alpha$**（英语课件也叫 *trouble finder*，插入导致失衡的新节点叫 *trouble maker*）：
- **只需在 $\alpha$ 处做 1 次旋转（单旋或双旋）**，旋转后 $\alpha$ 所在子树的高度会**恰好恢复到插入前的原高度**，因此更上层所有祖先自动恢复平衡！$\implies$ **AVL 插入至多只需 1 次旋转（$O(1)$ 次修正）**！

按“插入点落在 $\alpha$ 的哪条孙子路径”分为 4 种情形（`Case 1/4` 对称单旋，`Case 2/3` 对称双旋）：

### 2.2 四种旋转 ASCII 图解 + C11 源码（先看一般子树形态，再套具体数字）

#### 1) Case 1 · LL 失衡 $\implies$ `SingleRotateWithLeft`（右单旋：把左孩子 `b` 提上去当新根）
插入发生在失衡节点 `f` 的**左孩子的左子树（`BL`）**中：
```text
失衡前（BF(f) = +2）:                 右单旋后（BF(b)=0, BF(f)=0，树高恢复 h+2！）:
        f  (h+3)                              b  (h+2)
       / \                                   / \
  (h+2)b  FR(h)      ======>           (h+1)BL  f (h+1)
      / \                                      / \
(h+1)BL  BR(h)                             (h)BR  FR(h)
```
**核心 3 步记忆**：`b` 上位当根；`f` 降级当 `b` 的右孩子；**`b` 原来的右子树 `BR` 夹在 `b` 和 `f` 之间，顺理成章过继给 `f` 当左子树**（BST 大小关系 `BL < b < BR < f < FR` 完美守恒！）。
- **Case 4 · RR 失衡 $\implies$ `SingleRotateWithRight`（左单旋）**：完全左右镜像——把右孩子提上去，旧根降为新根左孩子，新根原左子树过继给旧根当右子树。

```c
static int Max(int a, int b) { return a > b ? a : b; }

/* Case 1 (LL)：f 与其左孩子 b 做单旋（向右转） */
Position SingleRotateWithLeft(Position f) {
    Position b = f->Left;
    f->Left = b->Right;                                    /* BR 过继给 f 当左子树 */
    b->Right = f;                                          /* f 降级为 b 的右孩子 */
    f->Height = Max(Height(f->Left), Height(f->Right)) + 1; /* 必须先更新低处的 f！ */
    b->Height = Max(Height(b->Left), f->Height) + 1;        /* 再更新高处的新根 b！ */
    return b;
}

/* Case 4 (RR)：f 与其右孩子 r 做单旋（向左转），与上面完全镜像 */
Position SingleRotateWithRight(Position f) {
    Position r = f->Right;
    f->Right = r->Left;
    r->Left = f;
    f->Height = Max(Height(f->Left), Height(f->Right)) + 1;
    r->Height = Max(Height(r->Right), f->Height) + 1;
    return r;
}
```

#### 2) Case 2 · LR 失衡 $\implies$ `DoubleRotateWithLeft`（先左旋左孩子，再右旋自己）
插入发生在失衡节点 `f` 的**左孩子 `b` 的右子树（`d` 处）**。**为什么单旋救不了？** 因为单旋后高的子树 `d` 会原封不动换边挂到 `f` 下面，失衡只是从左甩到了右（`041` p.113–114）！必须把中间值 **`d`（孙子节点）直接提成新根**：
```text
失衡前（插入在 DL 或 DR）:             第1步对 b 做 RR 单旋        第2步对 f 做 LL 单旋（最终结果）:
        f                                    f                             d
       / \                                  / \                          /   \
      b   FR       --对b左旋-->            d   FR     --对f右旋-->      b     f
     / \                                  / \                          / \   / \
    BL  d                                b   DR                       BL DL DR FR
       / \                              / \
      DL  DR                           BL  DL
```
- **手算秒杀口诀**：看 `f -> b -> d` 这三个节点的数值大小，**中间值 `d` 上去当根，最小的 `b` 当左，最大的 `f` 当右**，然后把 `BL, DL, DR, FR` 四棵子树按从左到右顺序依次挂满 4 个空位！
- **Case 3 · RL 失衡 $\implies$ `DoubleRotateWithRight`**：完全镜像（先对 `f->Right` 做 `SingleRotateWithLeft`，再对 `f` 做 `SingleRotateWithRight`）。

```c
/* Case 2 (LR)：左右双旋 = 先对左孩子左旋，再对 f 右旋 */
Position DoubleRotateWithLeft(Position f) {
    f->Left = SingleRotateWithRight(f->Left);
    return SingleRotateWithLeft(f);
}

/* Case 3 (RL)：右左双旋 = 先对右孩子右旋，再对 f 左旋 */
Position DoubleRotateWithRight(Position f) {
    f->Right = SingleRotateWithLeft(f->Right);
    return SingleRotateWithRight(f);
}
```

#### 3) 完整 AVL 插入代码（先走一般 BST 插入，再按失衡方向选 4 旋之一，`041` p.127）
```c
AvlTree AvlInsert(int X, AvlTree T) {
    if (T == NULL) {                         /* 【边界】空落点建新叶，Height = 0 */
        T = (AvlTree)malloc(sizeof(AvlNode));
        T->Element = X; T->Height = 0;
        T->Left = T->Right = NULL;
    } else if (X < T->Element) {             /* 【一般情况】插向左子树 */
        T->Left = AvlInsert(X, T->Left);
        if (Height(T->Left) - Height(T->Right) == 2) {
            if (X < T->Left->Element) T = SingleRotateWithLeft(T);   /* LL */
            else                      T = DoubleRotateWithLeft(T);   /* LR */
        }
    } else if (X > T->Element) {             /* 【一般情况】插向右子树 */
        T->Right = AvlInsert(X, T->Right);
        if (Height(T->Right) - Height(T->Left) == 2) {
            if (X > T->Right->Element) T = SingleRotateWithRight(T); /* RR */
            else                       T = DoubleRotateWithRight(T); /* RL */
        }
    }
    /* 【别漏！】每次递归返回前必须重算当前节点高度 */
    T->Height = Max(Height(T->Left), Height(T->Right)) + 1;
    return T;
}
```

### 2.3 AVL 删除（`041` p.142–150）与本节专属陷阱
- **核心区别（考场必考对比！）**：
  - **插入**：最多只需 **1 次旋转**（$O(1)$ 次修正），因为旋完后子树高度恢复原值，不影响更上层；
  - **删除**：删节点后沿回溯路径做旋转，**旋转后该子树高度可能比删除前减少 1**，这会继续向上连锁引发失衡 $\implies$ 最坏需要 **$O(h) = O(\log N)$ 次旋转**（一路修到根！每次旋转本身 $\Theta(1)$，故删除总时间仍为 $O(\log N)$）。
- **本节陷阱**：
  - **陷阱 1（高度更新顺序反了）**：单旋代码里必须**先更新降级后的旧根 `f->Height`**，再更新新根 `b->Height`，顺序反了算出的高度必错！
  - **陷阱 2（删除判定旋型别看删的键，要看高子树的 BF！）**：删除左子树节点导致 `BF(A) = -2` 时，看右孩子 `B` 的平衡因子：若 `BF(B) <= 0`（含 `0`！即右右高或等高）用 **RR 单旋**；若 `BF(B) == +1`（右左更高）才用 **RL 双旋**。

---

## 单元 3 · 磁盘 I/O 瓶颈与 B-Tree（`041` p.155–173, 216–227）

### 3.1 为什么 AVL 树存不下 $10^9$ 条数据？（磁盘块视角，`041` p.156–171）
- **内存 vs 磁盘速度差 1000 万倍**：主存（Main Memory, SDRAM）按**字节寻址（byte addressable）**，约 100 MHz；机械硬盘（Hard Drive）按**块寻址（block addressable，典型块大小 4 KiB = 4096 B）**，一次寻道（seek time）高达 **10 ms**，通过 **DMA（Direct Memory Access）** 一次把整块 4 KiB 读入内存——**读 1 个字节和读整块 4 KiB 一样慢！**
- **算一笔硬账（$N = 10^9$ 条数据，4B 键 + 4B 指针，4 KiB 块）**：
  - 用 **BST / AVL**：树高至少 $\lfloor \log_2 10^9 \rfloor = 29$，最坏 29 次磁盘 I/O $\approx \mathbf{290\text{ ms}}$！
  - 把一个 **4 KiB 磁盘块塞成一个多路节点（M-way tree）**：每块能塞 $4096 / (4+4) = 512$ 路分支，树高骤降为 $\log_{512} 10^9 \approx \mathbf{3}$，只需 **3 次磁盘 I/O（30 ms）**，快了近 10 倍！

### 3.2 $M$ 阶 B-Tree 的结构定义（`041` p.172, 217）
> ⚠️ **课件原话提醒**：这里按 Bayer & McCreight 原始 B-Tree 定义——**内部节点和叶子节点都存数据记录 `Di`，且所有关键字全局互异（只出现一次）**（别与下一节的 B+ Tree 混淆！）。

一棵 **$M$ 阶 B-Tree（B-tree of order $M$）** 满足 4 条铁律（如 $M = 3$ 即 **2-3 tree**，$M = 4$ 即 **2-3-4 tree**）：
1. **根节点（Root）**：要么本身是叶子（含 $1 \sim M-1$ 个键），要么至少有 **$2$** 个、至多有 **$M$** 个孩子；
2. **非根内部节点**：孩子数 $\in [\lceil M/2 \rceil,\; M]$ $\iff$ **关键字个数 $n \in [\lceil M/2 \rceil - 1,\; M - 1]$**（至少半满！）；
3. **所有叶子节点在同一深度（same depth）**；
4. 节点内有 $n$ 个升序键 $K_1 < K_2 < \dots < K_n$、对应 $n$ 条数据 $D_i$，以及 **$n + 1$ 个孩子指针** $A_0, A_1, \dots, A_n$（满足 $A_0 < K_1 < A_1 < K_2 < \dots < K_n < A_n$）。

### 3.3 B-Tree 插入与删除手算流程（以 $M = 3$ 为例：每节点 $1 \le n \le 2$ 个键，`041` p.218–227）

#### 1) 插入（新键永远先插进**叶子节点**！）
- **一般情况（插完后 $n \le M - 1$）**：按序放进该叶子，结束！
- **边界情况（溢出 $n = M$ 个键 $\implies$ 分裂 Split！）**：取中位数下标 $s = \lceil M/2 \rceil$，把 **$K_s$ 向上提（MOVE，不是复制！）** 进父节点，左半 $K_1..K_{s-1}$ 留原节点，右半 $K_{s+1}..K_M$ 进新节点；若父节点也溢出则连锁上裂，若**根节点分裂则建新根，整棵树长高 1 层**！

```text
M=3（最多2键）插入 90（课件 p.219）：
  插入前:       [ 50 ]                    插入 90 后右叶溢出 [60, 80, 90]:
               /      \                   取中间键 s=2 -> 80 上提进父节点！
          [20, 40]   [60, 80]             结果:      [ 50 | 80 ]
                                                    /     |     \
                                               [20, 40]  [60]   [90]
```

#### 2) 删除（先转到叶子，再处理下溢 Underflow！`041` p.222–227）
- **步骤 0（若目标键在内部节点）**：用它的**中序后继（右子树最小键，必在叶子！）** 或中序前驱覆盖它，转化为**在叶子中删除该后继键**。
- **一般情况（删完后叶子剩余键数 $n \ge \lceil M/2 \rceil - 1$）**：直接结束！
- **边界情况（叶子下溢 $n < \lceil M/2 \rceil - 1$）**：
  - **优先借位（Rotation / Borrow）**：若相邻兄弟节点有富余（键数 $> \lceil M/2 \rceil - 1$），**父节点夹在两者间的分隔键下沉**进当前节点，**兄弟最靠近的那端边界键上提**进父节点（三方顺/逆时针转一格），结束！
  - **兄弟也借不出 $\implies$ 合并（Merge）**：**把父节点分隔键拉下来**，连同当前节点和兄弟节点合成一个新节点；若父节点因此下溢，对父节点递归重复检查（直到根空时降高 1 层）。

```text
M=3（最少1键）借位 vs 合并对比（课件 p.225-226）：
  【借位】删 50（右兄 [61,70] 有富余）:        【合并】接着删 53（右兄 [70] 仅1键借不出）:
    父 [53 | 90]             父 [61 | 90]        父 [61 | 90]             父 [ 90 ]
       /   |   \     ===>       /   |   \           /   |   \     ===>       /   \
    [50] [61,70] [100]       [53]  [70] [100]    [53]  [70] [100]        [61,70] [100]
    (53下沉，61上提!)                             (父键61下沉与空节点、70合并成[61,70]!)
```

---

## 单元 4 · B+ Tree（考场绝对重头戏！）与 B* Tree（`041` p.173–215 + `Daniel.pdf` p.6–8）

### 4.1 为什么还要从 B-Tree 升级到 B+ Tree？
B-Tree 把每条 100 B 的数据记录也塞进了内部节点，导致一个 4 KiB 块只能存 $\lfloor (4096-4)/108 \rfloor = 37$ 条记录（38 路树，高 5 层，比 512 路慢 67%！）。**B+ Tree 的绝招**：
1. **所有真实数据记录全部下沉到叶子块（Leaf Blocks）**；
2. **内部节点变成纯粹的“导航路标”**（只存 Key + 指针，4 KiB 又能塞回 512 路，10 亿条数据树高仅 3–4 层！）；
3. **所有叶子块用指针按升序串成链表（singly / doubly linked list）** $\implies$ 范围查询（如 `10 <= x <= 50`）找到 `10` 后顺链表横扫即可，不用反复回溯！

### 4.2 考场简化版 $M$ 阶 B+ Tree 铁律（`041` p.195 **Simplified, in Exam**！）
- **叶子节点**：存全部真实数据/关键字，全部位于同一深度，每叶含 **$\lceil M/2 \rceil - 1 \le n \le M - 1$** 个键（全树仅 1 个节点时，根即单叶，可含 $0 \le n \le M - 1$ 个键）；
- **内部节点**：根（非叶时）有 $2 \sim M$ 个孩子；其余内部节点有 **$\lceil M/2 \rceil \sim M$** 个孩子（即 $\lceil M/2 \rceil - 1 \sim M - 1$ 个导航键）；
- **路由规则（`041` p.192–193）**：内部节点的第 $k$ 个导航键 = **第 $k+1$ 棵子树的最小关键字**（即左侧子树全部 $< K_i$，右侧子树全部 $\ge K_i$！）。

### 4.3 B+ Tree 插入分裂 vs 删除合并（与 B-Tree 的 **2 处致命区别！**）

#### 1) 插入分裂（**区别 1：叶子分裂是 COPY 上去，不是 MOVE！**）
- **一般情况**：找到对应叶子插入后键数 $\le M - 1$，直接结束。
- **叶子溢出分裂（$n = M$ 个键）**：切成左右两叶，把**右叶的最小键（中间值）复制（COPY）一份**插入父节点当路标——**注意该键必须依然留在右叶里**（因为所有数据都在叶子！）；
- **内部节点溢出分裂**：与 B-Tree 一样，把中间导航键 **上提（MOVE）** 进更上一层父节点（不保留副本）。

```text
M=3（每节点 1~2 键）B+ Tree 依次插入 1, 2, 3（课件 p.197）：
  插 1, 2:  [1, 2]
  插 3 溢出 [1, 2, 3] -> 裂成左叶 [1] 与右叶 [2, 3]，COPY 2 上去当根路标！
              [ 2 ]          <-- 内部导航：左 < 2，右 >= 2
             /     \
           [1] <-> [2, 3]    <-- 叶子链表保留全部数据 1, 2, 3！（注意 2 仍在右叶！）
```

#### 2) 删除借位与合并（**区别 2：叶子合并删父键，内部合并拉父键！** `041` p.206–212 & `Daniel.pdf` p.6–8）
按课件 **Left Priority（左兄弟优先）** 处理叶子下溢（$< \lceil M/2 \rceil - 1$ 键）：
1. **一般情况**：直接从叶子删除后键数仍合法 $\implies$ 若删掉的键恰好也是上方某个内部路标，顺手更新该路标（如课件 p.207 删 `17`）。
2. **叶子下溢 $\to$ 先看左兄弟借（Rotate），借不到看右兄弟借**：
   - 从左兄弟借其**最大键**（或从右兄弟借其**最小键**）挪过来，并同步更新父节点中夹在两叶之间的导航路标（等于新右叶的最小键）。
3. **左右兄弟都借不出 $\to$ 合并（Merge，⚠️ 区分叶子 vs 内部！）**：
   - **叶子节点合并**：合并两叶，直接**删除（Delete）**父节点中夹在两叶之间的导航键（因为所有数据全在叶子里，删路标不会丢数据！）；
   - **内部节点合并（`Daniel.pdf` p.7 专门强调！）**：若删路标导致父内部节点下溢且无法借位，合并两个内部节点时，**必须把更上一层父节点的分隔键拉下来（Include parent key）**并入合并后的内部节点！
   - 若根节点合并后只剩 0 个键（仅 1 个孩子），删旧根、该孩子升为新根，树高 $-1$。

### 4.4 B* Tree（`041` p.214，了解选择题考点）
- B-Tree / B+ Tree 要求节点至少 **$1/2$ 满**；**B* Tree** 把空间利用率下限提高到 **$2/3$ 满**——节点满时先向**左右兄弟再分配（redistribution）**，只有兄弟也全满时才把 2 个满节点裂成 3 个 $2/3$ 满的节点。

### 4.5 磁盘树高计算样板（`041` p.179–190）
- 设块大小 $4096\text{ B}$，键 $4\text{ B}$、指针 $4\text{ B}$、每条记录 $100\text{ B}$：
  - 叶子容量 $L = \lfloor 4096 / (4 + 100) \rfloor = \mathbf{39}$ 条记录/叶；
  - 内部路数 $M = 4096 / (4 + 4) = \mathbf{512}$ 路；
  - 存 $10^9$ 条记录需 $\lceil 10^9 / 39 \rceil \approx 2.56 \times 10^7$ 个叶块：
    - **最好情况（全满）**：$h = \lceil \log_{512}(10^9/39) \rceil = \mathbf{3}$（根常驻内存时仅需 3 次磁盘读 = 30 ms）；
    - **最坏情况（全半满：$M/2=256,\; \lceil L/2 \rceil = 20$）**：$h = \lceil \log_{256}(10^9/20) \rceil = \mathbf{4}$。

---

## 附录 A · 全章英文术语速查表（覆盖附录 C 全部原词，零悬空词！）
| 英文原词 | 中文含义 | 考场核心语境 |
| --- | --- | --- |
| **AVL Tree / Height-Balanced** | AVL 树 / 高度平衡 | 任意节点 $|h_L - h_R| \le 1$，空树高度为 `-1` |
| **Balance Factor (`BF`)** | 平衡因子 | $\text{BF}(\text{node}) = h_L - h_R \in \{-1, 0, +1\}$ |
| **Fibonacci Number / Golden Ratio ($\phi$)** | 斐波那契数 / 黄金比例 | $F(h)+1$ 为斐波那契数，$h \le 1.4404\log_2(n+1)-1.3277$ |
| **Single Rotation (`LL` / `RR`)** | 单旋转（左左/右右失衡） | `SingleRotateWithLeft`（右转）/ `SingleRotateWithRight`（左转） |
| **Double Rotation (`LR` / `RL`)** | 双旋转（左右/右左失衡） | `DoubleRotateWithLeft` / `DoubleRotateWithRight`，孙节点上位 |
| **Trouble Finder / Trouble Maker** | 最低失衡祖先 $\alpha$ / 导致失衡的新节点 | 插入只需在最低失衡节点 $\alpha$ 处做 1 次修正 |
| **Byte Addressable / Block Addressable** | 按字节寻址（内存）/ 按块寻址（磁盘） | 磁盘按 4 KiB 块通过 **DMA（直接内存访问）** 整块读写 |
| **Seek Time** | 寻道时间 | 机械硬盘约 10 ms，比内存慢约 1000 万倍 |
| **M-Way Search Tree / Order $M$** | $M$ 路搜索树 / 阶数 $M$ | 每个内部节点至多有 $M$ 个孩子、$M-1$ 个键 |
| **B-Tree (`2-3` / `2-3-4` tree)** | B 树（平衡多路搜索树） | 内部与叶子均存数据，键互异；分裂时中位键 **MOVE** 上去 |
| **B+ Tree (Leaf Blocks / Internal Blocks)** | B+ 树（叶子块 / 内部索引块） | 数据全在叶子且叶子成链表；叶分裂中位键 **COPY** 上去 |
| **Split / Redistribution (Rotation) / Merge** | 分裂 / 再分配（借位旋转）/ 合并 | 插入溢出用 Split；删除下溢优先借位、其次合并 |
| **Left Priority System** | 左兄弟优先策略 | 课件 B+ 树删除借位/合并默认先看左兄弟再看右兄弟 |
| **B* Tree** | B* 树 | 要求节点至少 **$2/3$ 满**（B/B+ 树为 $1/2$ 满） |

---

## 附录 B · 终极对比速查表（AVL vs B-Tree vs B+ Tree）
| 对比维度 | AVL Tree | $M$ 阶 B-Tree（课件 §5.4） | $M$ 阶 B+ Tree（考场简化版 p.195） |
| --- | --- | --- | --- |
| **主战场** | 主存（Main Memory） | 外存 / 磁盘块 | 数据库外存索引（MySQL 等） |
| **高度界** | $\le 1.44 \log_2(n+1)$ | $O(\log_{\lceil M/2 \rceil} N)$ | $O(\log_{\lceil M/2 \rceil} N)$（路数 $M$ 更大更矮！） |
| **数据存放位置** | 每个节点 | 内部节点 + 叶子节点 | **全部只在叶子节点** |
| **关键字重复性** | 互异 | 全局互异（只出现 1 次） | 内部路标键在叶子中重复出现 |
| **插入调整** | 至多 **1 次**单/双旋 | 叶满则中位键 **MOVE** 上提分裂 | 叶满则中位键 **COPY** 上提分裂（内部仍 MOVE） |
| **删除调整** | 最坏 **$O(\log N)$ 次**旋转 | 先借位，借不出则拉父键合并 | 先左后右借位；**叶合并删父键，内部合并拉父键** |

---

## 附录 C · PPT 与文献逐页覆盖校验表（`041-tree.pptx` p.70–236 零遗漏）
| 课件章节 | 页码范围 | 核心知识点 | 对应单元 |
| --- | --- | --- | --- |
| §4 AVL Definition & Height | p.70–86 | Motivation, Balance Factor `BF`, Empty height `-1`, Minimum nodes $F(h)=F(h-1)+F(h-2)+1$ (Fibonacci & Golden ratio $1.44\log n$), `AvlNode` with `int Height` ($O(1)$ vs $O(n)$) | 单元 1 |
| §4.1 AVL Insertion | p.87–141 | Deepest unbalanced node $\alpha$, 4 cases (LL/LR/RL/RR), Single & Double Rotations C code, `Insert` code, 8-bit height note, full insertion exercises | 单元 2 |
| §4.2 AVL Deletion & Arrays | p.142–154 | Deletion cascading $O(h)$ rotations, RR Deletion diagram, AVL as Array ($O(n^{1.44})$ space), AVL summary | 单元 1, 单元 2 |
| §5.1–5.2 Hard Drives & M-Way | p.155–173 | Byte vs Block addressable (4 KiB, DMA, 10 ms seek time), $10^9$ items BST (290 ms) vs 512-way (30 ms) vs 38-way with 100B records (+67%), B-Tree overview | 单元 3 |
| §5.3 B+ Tree & B* Tree | p.174–215 | Move data to leaves, 4 KiB leaf ($L=39$) & internal ($M=512$) height calculation (best 3 / worst 4), Simplified Exam B+ Tree (p.195), Insert Split (COPY), Delete Rotation (Left Priority) & Merge (leaf vs internal `Daniel.pdf` p.7), B* Tree (2/3 full) | 单元 4 |
| §5.4 B-Tree Operations | p.216–227 | B-Tree node layout $(n, A_0, K_1D_1,\dots,A_n)$, Insert 3 cases (MOVE split), Delete (replace with successor in leaf $\to$ Rotation/Borrow vs Merge pulling down parent key) | 单元 3 |
| §6 Chapter Exercises | p.228–236 | Tree traversal/reconstruction, Post-order Threaded BT, BST partition property, AVL insert/delete `{53,17,...}`, (2-3) B-Tree & B+ Tree `20,30,50,52,60,68,70` | 见 M3 & M4 练习卷 |
