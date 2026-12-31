# Memory-R1

## **研究结构**

- **问题：LLM无状态 外部记忆靠启发式规则容易误删**
- **设计：Memory manager + Answer agent**
  - **规划任务**
  - **PPO训练 GRPO训练 设计奖励信号**
- **实验：**
  - **原始实验**
    - **模型和数据库选择**
    - **确定指标和基准**
    - **第一步memory manager学习记忆库操作并进行微调**
    - **第二步answer agent根据奖励信号学习记忆蒸馏并进行微调**
  - **泛化和扩展性**
  - **消融实验**
- **结论和局限**
- **附录**

## Abstract

- 问题
  - **大模型stateless + 上下文长度限制推理**
  - **现有方案大多给大模型外置记忆库，但是大多是静态和启发性的，缺乏对记忆的学习机制**
- Memory-R1
  - Memory Manager
    - 学习固定操作： **ADD，UPDATE，DELETE，NOOP**
  - Answer AGent
    - 根据有关输入进行推理和筛选相关的记忆
  - 二者都根据结果导向的强化学习（outcome-driven RL）进行微调（fine tuned）（PPO、GRPO）

## 1 Introduction

- 大模型的记忆受上下文长度限制，使得其在长对话或不断推进的项目中无法及时维护相关信息
  > - Tensor Brain framework：有索引层和表征层的双层张量网络
  > - 其他研究采用RAG，将检索到的记忆作为提示词交给大模型
    >> - 可能使得检索返回的信息太多或太少影响输出结果
    >> - 返回结果缺乏整理和优先级排序，使得大模型在大量有关无关信息间检索，容易被噪音误导
- 记忆管理：决定对记住、更新和删除哪些内容
  > - 数据库CRUD型操作：create read update delete
  > - Mem0：add update delete noop —— 本文采取这种方法
  > - 现有方案大多依靠 vanilla LLMs
    >> - 没有根据正确性的学习信号 —— 收养小狗对话
  > - 监督学习帮助有限，每一条都给出标注不显示
- 根据一些现有研究，认为RL是“missing ingredient”
- 两个特化的agent
  - memory manager
  - answer agent
    - memory distillation policy
    - 都经过ppo grpo的微调
- 成果
  > - 仅使用152对问答对达到较高准确率
  > - 在locomo基准下……
  > - llama基座下，在三种测试下达到……
  > - *~~基准和测试标准的选择？与开源模型尺寸的关系在哪里讨论了？~~*
- **贡献总结为**
  - **memory-R1**
  - **高效的微调策略**
  - **一个深度的RL选择、模型尺寸、记忆设计的分析**

## 2 Realated Work

### 记忆增强的大模型agent

- LoCoMo
- ReadAgent MemoryBank MemGPT

### LLM与RL

- 从静态的微调转向动态、交互式的反馈
- 传统：通过RLHF与人类需求对齐
- 将RL用于更结构化的决策问题：工具调用、网络搜索、决策路径
- 重申一次上面的内容

## 3 Method

- 针对的限于multi-session dialogue tasks
  - 每个dialogue包含多个sessions，每个sessions中有多个turns
  - 挑战：回答一个问题需要综合跨多组session的信息
- memory manager使用四种操作维护并更新记忆状态，总结值得记住的信息，作为RAG的一部分
- answer agent对检索到的记忆根据distillation policy过滤噪音并根据最相关信息进行推理

### 对memory manager的RL微调

- 指定任务 $$(o, m′) ∼ πθ(· | x, Mold)$$ ：找出那种操作能够使得answeragent 的回答最准确
  - *a partially constructed memory bank*
  - *a new dialogue turn with information relevant to downstream QA*
- PPO —— *为什么使用这两个，而没有采用DPO等？* 公式也看不懂就不写了
- GRPO 也是一个看不懂的公式
- 设计奖励 —— outcome driven
  - 会根据这一次操作对后续回答的影响判断
  - 将此次操作更新给“frozen"的answeragent
    - *“frozen”是什么意思？因为从其公式和流程来看，answer agent似乎并没有什么实时状态的更新，那这个frozen是什么意思？*
  - 对比predicted answer和事实得到reward
  - ~~*使用exact match？为什么？是否会出现错漏判？*（具体是怎么实现的？光说了好处也没说风险）~~

### 对answer agnet的RL微调

- 制定任务：通过记忆库在多轮对话中回答问题
  - *为什么选择60各candidate memory？有什么讲究吗*
- PPO、GRPO *文中是说二者使用一样的权重吗？是出于什么理由*
  - GRPO uses the same importance ratio as PPO
- 设计奖励
  - 根据和标准答案的一致性决定奖励
  - *optimizing for intermediate steps是什么情况？会有什么表现？*

## 4 Experiments

### setup

- dataset and model
  - dataset：LoCoMo MSC LongMemEval
    - LoCoMo：单跳、多跳、时序推理、开放域 *AI还说有advasarial类，似乎没有测*
    - 训练、验证、测试为1：1：8 （有先前论文支撑）
    - ——>附录B
- evaluation metrics
  - F1 —— token级别；BLEU-1 —— 单词级别；LLM —— 语义级别 <——> 刚才EM的问题
- Baselines
  - locomo：这里的应该是一种框架而不是原来的数据集
  - A-Mem，Mem0
  - MemoryOS：将记忆视为LLM的操作系统（这个想法听着是挺有意思的）
  - Memory-SFT：作者自己框架的一种变体，通过监督学习进行微调
  - 保证公平：模型保持一致，temperature和输出限制保持相同

### main results

- 表格结构
  - 横向：五个衡量维度，每个维度下各自包含上述的三种评价标准
  - 纵向：两种模型，每个模型对应五个用于对照的模式和研究关注的两种
- 结论是GRPO训练的结果最好，PPO稍差一些
- *SFT使用GPT-5监督训练的？这个过程具体是怎么操作的？得出的结果驱动的优化更有效的结论可不可靠*

### generalization and scalability

- 折线图中包含了对qwen的不同尺寸模型结果的比较 —— scalability
- 雷达图中引入先前提及的另外两种基准，但是没有在其相关的数据集上训练过 —— generalization

### ablation study

- 图表
  - 除d外，每幅图表示这个流程下缺少了哪一部分
  - 每幅图左至右分别是三种标准下的分数
  - 每种标准下，分别对比没有训练的和用PPO/GRPO训练的结果
- 然后就是三个方面分别说明图表
  > outcome-driven RL enables more effective memory operations than scripted control
  > reward-driven fine-tuning enhances answer quality beyond static retrieval
  > filtering irrelevant memories reduces noise and improves reasoning
- memory manager 能力和回答提升的关系
  - 同样的三个标准三种训练，但是memory manager使用不同的模型
- RL policy
  - 图表：两种模型在不同的训练阶段按照EM规则得到的奖励
    - GRPO初期提高的快
    - 最后趋于一致
  - 两个问题
    - *Llama模型50步左右掉下来是什么原因？*
    - *GRPO早期的快速提高只说了"likelu due to"好像没有详细解释*
- reward design analysis
  - 根据J的奖励 vs 根据EM的奖励
  - 关于表格中结果的解释：J训练得到的回答更长、描述性个更强，在另外两种规则下被惩罚
  - 因为EM在三种标准下相对更平衡因此选择EM  <——> 刚才EM的问题
- Comparison of Learned Memory Distillation and Reranking
  - 这一块是主要没太理解的地方
  - （经询问AI）
  - 传统业界做法是使用reranker重新打分
  - 准确率和延迟的对比说明精度高且推理延迟低

- **消融实验**
  - 去掉memory manager / answer agent / memory distillation —— 模型全流程
  - 更强模型的作用 —— memory manager
  - 不同RL方法的对比 —— answer agent
  - 奖励方法的对比与选取 —— answer agent
  - 与reranker的对比 —— 对比传统做法

## 5 结论

## limitations

- dialogue-centric
- multimodal data
- 分别训练
- end-to-end multi-agent RL （这是什么）

## 附录

- A
  - A1
    - 收养狗狗 & 养乌龟与动物过敏 —— 对比两种memory manager的处理效果
    - *这里的RL训练对于memory manager中的模型而言是什么？后训练？*
  - A2
    - 用RL微调后的记忆检索更有准确，能够识别干扰项
    - 未训练的模型已被干扰的解释也用的是"likely"
- B dataset details
  - test data：Locomo（主要数据集） MSC（开放域？） longmemeval（更强调broader generalization）
  - training data
    - 两个agent的数据各自不同
    - memory manager
      - 每次整理过去24论的信息*这个数据的选取？*
      - 算法：
        - *为什么算法说的50论和前面说的24论不一样？*
        - 对每个对话的每一轮建立记忆库，将其与当前对话轮与之前的相关问答结合起来以元组形式返回
    - answer agent
      - 用RAG在记忆库中找出60组候选数据，将得到的结果与问题+标准答案进行对照，作为训练基础
      - 算法：
        - *到底是"top-30"还是60？*
- C 提示词（我没太仔细看）
- D implementation etails
  - 用的显卡、提示词改编等的根据、学习率和几个不太看得懂的参数
- E algorithm 是不是打错了？？？
  - 记忆库创建、记忆增强的生成、
  - memory manager训练时answeragent只用于生成回答作为奖励信号；反之，memory manager则保持不变作为稳定的记忆输入
- F extended results and type-level analysis
  - 这一块也是没太理解是在干什么
- G latency analysis
  - efficiency
  - 标准：50% & 95%
  - 两种模型，各三个阶段*三个标准，各三种训练
  - 结论：没有引入不可接受的推理开销
    - 记忆操作和检索在各个条件下基本稳定，answer agent差别较大，说明GRPO鼓励更精简高效的推理
  - 准确率与延迟的关联
