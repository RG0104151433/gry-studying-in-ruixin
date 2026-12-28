# 板块 A（静电场 Chap 19–22）全部物理量与公式关系总网

> **定位**：覆盖《大学物理 II（全英文）》静电场全部 4 章（Chap 19 电荷与静电场、Chap 20 高斯定理、Chap 21 电势与电势梯度、Chap 22 导体、电容、电介质与电场能量），用于**厘清易混符号（$E, V, U, W, D, P$ 等）、快速核对量纲、串联微积分与代数转换路径**，并作为进入板块 B（Chap 25–26 磁场）对偶迁移的总地基。

---

## 一、静电场全物理量关系总图

```mermaid
flowchart TB
    subgraph SRC["1. 电荷源 (Source)"]
        Q["自由电荷 q, lambda, sigma, rho"]
        QB["束缚电荷 q', sigma', rho'"]
    end

    subgraph FIELD["2. 场矢量 (Fields)"]
        D["电位移矢量 D (C/m^2)"]
        E["电场强度 E (N/C = V/m)"]
        P["极化强度 P (C/m^2)"]
        PHI["电通量 Phi_E (N*m^2/C)"]
    end

    subgraph POT["3. 标量势 (Potential)"]
        V["电势 V 与电势差 Delta V (V = J/C)"]
    end

    subgraph EN["4. 器件、力学与能量 (Device, Force & Energy)"]
        C["电容 C = Q_free / V (F)"]
        U["电势能 / 静电能 U (J)"]
        UE["电场能量密度 u_e (J/m^3)"]
        W["做功 W_E, W_ext, W_source (J)"]
        F["静电力 F 与力矩 tau (N, N*m)"]
    end

    Q -- "高斯定理: oint D·dS = sum q_free" --> D
    Q -- "库仑积分 / 真空高斯" --> E
    QB -- "与自由电荷共同产生 E" --> E
    D -- "E = D / (eps_0 eps_r)" --> E
    E -- "P = eps_0(eps_r - 1)E" --> P
    P -- "sigma' = P·e_n ; q'_in = -oint P·dS" --> QB
    E -- "通量积分: int E·dA" --> PHI

    Q -- "标量叠加: int dq / (4 pi eps_0 r)" --> V
    E -- "线积分: V_a - V_b = int_a^b E·dl" --> V
    V -- "负梯度: E = -grad V" --> E

    Q -- "C = Q_free / V" --> C
    V -- "C = Q_free / V" --> C
    C -- "U = Q^2/(2C) = (1/2)CV^2" --> U
    D -- "u_e = (1/2) D·E" --> UE
    E -- "u_e = (1/2) eps E^2" --> UE
    UE -- "体积分: int u_e dVol" --> U
    V -- "单电荷 U = qV ; 系统 (1/2)sum q_i V_i" --> U
    E -- "F = qE ; tau = p x E" --> F
    U -- "虚功法: dW_ext + dW_source = dU" --> W
    W -- "F_ext = dW_ext / dx ; F_E = -F_ext" --> F
```

---

## 二、全部物理量全维度总表（符号、定义、标/矢量、量纲与章节）

| 符号 | 中文 / 英文名称 | 标 / 矢 | 核心定义 / 本构式 | SI 单位与等价量纲 | 章节 |
| :---: | :--- | :---: | :--- | :--- | :---: |
| $q$（$\lambda, \sigma, \rho$） | 电荷量 / 线·面·体电荷密度（`charge / density`） | 标量 | $q = Ne$；$dq = \lambda dl = \sigma dA = \rho d\mathcal{V}$ | $\text{C}$；$\text{C/m}, \text{C/m}^2, \text{C/m}^3$ | 19 |
| $\vec{F}$ | 静电力（`electrostatic force`） | 矢量 | $\vec{F} = \dfrac{1}{4\pi\varepsilon_0}\dfrac{q_1 q_2}{r^2}\hat{r} = q_0\vec{E}$ | $\text{N} = \text{kg}\cdot\text{m/s}^2$ | 19 |
| $\vec{E}$ | 电场强度（`electric field`） | 矢量 | $\vec{E} = \dfrac{\vec{F}}{q_0} = -\nabla V$ | $\text{N/C} = \text{V/m}$ | 19–22 |
| $\Phi_E$ | 电通量（`electric flux`） | 标量 | $\Phi_E = \displaystyle\int \vec{E}\cdot d\vec{A}$；闭合面 $\oint \vec{E}\cdot d\vec{A} = \dfrac{q_{\text{in,total}}}{\varepsilon_0}$ | $\text{N}\cdot\text{m}^2/\text{C} = \text{V}\cdot\text{m}$ | 20 |
| $\vec{p}$ | 电偶极矩（`electric dipole moment`） | 矢量 | $\vec{p} = q\vec{l}$（方向由 $-q$ 指向 $+q$） | $\text{C}\cdot\text{m}$ | 19, 22 |
| $\vec{\tau}$ | 偶极子所受力矩（`torque`） | 矢量 | $\vec{\tau} = \vec{p}\times\vec{E}$ | $\text{N}\cdot\text{m}$ | 19 |
| $V$（部分书用 $\varphi$） | 电势（`electric potential`） | 标量 | $V = \dfrac{U}{q_0}$；$V(P) = V(P_0) + \displaystyle\int_P^{P_0} \vec{E}\cdot d\vec{l}$ | $\text{V} = \text{J/C}$ | 21 |
| $\Delta V$（部分课件用 $U$） | 电势差 / 电压（`potential difference / voltage`） | 标量 | $V_a - V_b = \displaystyle\int_a^b \vec{E}\cdot d\vec{l} = \dfrac{W_{ab}}{q_0}$ | $\text{V} = \text{J/C}$ | 21–22 |
| $U$ | 电势能 / 静电能（`potential / electrostatic energy`） | 标量 | 点电荷 $qV$；偶极子 $-\vec{p}\cdot\vec{E}$；电荷系 $\frac{1}{2}\sum q_i V_i$；电容 $\frac{Q^2}{2C} = \frac{1}{2}CV^2 = \frac{1}{2}QV$ | $\text{J} = \text{N}\cdot\text{m} = \text{C}\cdot\text{V}$ | 19, 21, 22 |
| $W$（$W_E, W_{\text{ext}}, W_{\text{source}}$） | 功（电场力功 / 外力功 / 电源功） | 标量 | $W_E = -\Delta U$（单粒子）；恒压电源 $W_{\text{source}} = V\Delta Q$；虚功总账 $dW_{\text{ext}} + dW_{\text{source}} = dU$ | $\text{J}$ | 21–22 |
| $C$ | 电容（`capacitance`） | 标量 | $C = \dfrac{Q_{\text{free}}}{V}$（仅由几何结构与介质决定） | $\text{F} = \text{C/V}$ | 22 |
| $\varepsilon_0, \varepsilon_r(\kappa), \varepsilon$ | 真空介电常数 / 相对介电常数 / 介电常数 | 标量 | $\varepsilon_0 = 8.854\times 10^{-12}\text{ C}^2/(\text{N}\cdot\text{m}^2) = \text{F/m}$；$\varepsilon = \varepsilon_0\varepsilon_r = \kappa\varepsilon_0$ | $\varepsilon_0, \varepsilon$：$\text{F/m}$；$\varepsilon_r$：无量纲 | 19, 22 |
| $\vec{P}$ | 极化强度（`electric polarization`） | 矢量 | $\vec{P} = \dfrac{\sum\vec{p}_i}{\Delta\mathcal{V}} = \varepsilon_0(\varepsilon_r - 1)\vec{E}$ | $\text{C/m}^2$ | 22 |
| $\sigma', q'_{\text{in}}, \rho'_{\text{bulk}}$ | 束缚（极化）电荷（`bound / polarized charge`） | 标量 | $\sigma' = \vec{P}\cdot\vec{e}_n$（$\vec{e}_n$ 指向介质外）；$q'_{\text{in}} = -\oint \vec{P}\cdot d\vec{S}$；$\rho'_{\text{bulk}} = -\nabla\cdot\vec{P}$ | $\sigma'$：$\text{C/m}^2$；$q'$：$\text{C}$ | 22 |
| $\vec{D}$ | 电位移矢量（`electric displacement`） | 矢量 | $\vec{D} = \varepsilon_0\vec{E} + \vec{P} = \varepsilon_0\varepsilon_r\vec{E}$；$\displaystyle\oint \vec{D}\cdot d\vec{S} = \sum q_{\text{free}}$ | $\text{C/m}^2$ | 22 |
| $u_e$ | 电场能量密度（`energy density`） | 标量 | $u_e = \dfrac{dU}{d\mathcal{V}} = \dfrac{1}{2}\vec{D}\cdot\vec{E} = \dfrac{1}{2}\varepsilon_0\varepsilon_r E^2 = \dfrac{D^2}{2\varepsilon_0\varepsilon_r}$ | $\text{J/m}^3 = \text{N/m}^2$ | 22 |

> **常用物理常数换算速记**：
> - $k = \dfrac{1}{4\pi\varepsilon_0} \approx 8.99\times 10^9\text{ N}\cdot\text{m}^2/\text{C}^2$；$\varepsilon_0 \approx 8.85\times 10^{-12}\text{ C}^2/(\text{N}\cdot\text{m}^2)$；
> - $e = 1.60\times 10^{-19}\text{ C}$；$1\text{ eV} = 1.60\times 10^{-19}\text{ J}$。

---

## 三、最高频 6 组易混符号与概念辨析（专治“看着都像，代入就错”）

| 易混组 | 核心差异 | 考场防错准则 |
| :--- | :--- | :--- |
| **1. $U$ 的一符多义**<br>（电势能 vs 电压） | 教材与大部分课件用 **$U$ 表示能量（J）**、**$V$ 表示电势/电压（V）**；但郑宁老师 `Chap22-part 2.pdf` P12–13 偶用 $U$ 表示电压（国内教材习惯）。 | 看语境与单位：若写作 $C = Q/U$ 则 $U$ 是电压；若写作 $U = \frac{1}{2}CV^2$ 或 $U = qV$ 则 $U$ 是能量。**自己作答统一用 $V$ 表电势/电压、$U$ 表能量**，绝不混写。 |
| **2. $V$ vs $U$ vs $W$**<br>（场的属性 vs 能量 vs 过程功） | - $V$ 是**空间点的场属性**（与放不放试探电荷无关），依赖零势点选择；<br>- $\Delta V$ 是两点电势差，与零势点无关；<br>- $U$ 是状态量（能量）；$W$ 是过程量（功）。 | - 单电荷在外场中：$U = qV$（**无 $\frac{1}{2}$**）；<br>- 点电荷系统总相互作用能：$U_{\text{sys}} = \frac{1}{2}\sum q_i V_i$（**有 $\frac{1}{2}$** 防重复计数）；<br>- 电容器储能：$U = \frac{1}{2}QV$（**有 $\frac{1}{2}$**，因充电电压从 $0$ 升到 $V$）。 |
| **3. $W_E$ vs $W_{\text{ext}}$ vs $W_{\text{source}}$**<br>（三种功的正负号与倍数） | - $W_E$：静电力做功；<br>- $W_{\text{ext}}$：人手/外力做功（准静态下 $W_{\text{ext}} = -W_E$）；<br>- $W_{\text{source}}$：恒压电源做功 $= V\Delta Q = 2\Delta U$（**断电时为 0**）。 | 永远写唯一总账：**$dW_{\text{ext}} + dW_{\text{source}} = dU$**（准静态 $dK = 0$）。<br>- 断电（恒荷）：$F_{\text{ext}} = +\left(\frac{\partial U}{\partial x}\right)_Q$，$F_E = -\left(\frac{\partial U}{\partial x}\right)_Q$；<br>- 接电（恒压）：$F_{\text{ext}} = -\left(\frac{\partial U}{\partial x}\right)_V$，$F_E = +\left(\frac{\partial U}{\partial x}\right)_V$。 |
| **4. $\vec{E}$ vs $\vec{D}$ vs $\vec{P}$**<br>（介质三矢量） | - $\vec{E}$：真实受力场（$\vec{F} = q\vec{E}$），由**自由 + 束缚**电荷共同决定；<br>- $\vec{D}$：数学辅助场，高斯定理右端**只含自由电荷**；<br>- $\vec{P}$：单位体积偶极矩，直接决定束缚电荷 $\sigma' = \vec{P}\cdot\vec{e}_n$。 | 线性各向同性介质中三者**方向相同**：$\vec{D} = \varepsilon_0\vec{E} + \vec{P} = \varepsilon_0\varepsilon_r\vec{E}$，$\vec{P} = \varepsilon_0(\varepsilon_r - 1)\vec{E}$。<br>注意量纲：$[\vec{D}] = [\vec{P}] = [\sigma] = \text{C/m}^2$，而 $[\vec{E}] = \text{V/m}$。 |
| **5. $q_{\text{free}}$ vs $q'$（$\sigma_0$ vs $\sigma'$）**<br>（谁进高斯、谁进电容） | - 真空高斯定理 $\oint \vec{E}\cdot d\vec{S} = \dfrac{q_{\text{free}} + q'}{\varepsilon_0}$；<br>- 介质高斯定理 $\oint \vec{D}\cdot d\vec{S} = q_{\text{free}}$；<br>- 电容定义 $C = \dfrac{Q_{\text{free}}}{V}$。 | 算电容 $C$ 分子**永远是自由电荷 $Q_{\text{free}}$**；算束缚电荷总量 $Q_{\text{bound}} = \sigma'\cdot S_{\text{面}}$ 切勿漏乘面积！ |
| **6. 导体 vs 非导体（绝缘体）**<br>（英文审题头号杀手） | `conducting / metal`：内部 $\vec{E}=\vec{0}$、等势体、净电荷只在表面、静电能全在导体外、紧邻表面 $E = \sigma/\varepsilon_0$。<br>`nonconducting / insulating`：电荷可体分布（内部 $E \neq 0$）、薄绝缘片两侧 $E = \sigma/(2\varepsilon_0)$。 | 读题第一步圈出 `conducting` 或 `nonconducting`；尤其注意孤立导体球能量积分区间为 $[R, \infty)$ 而非 $[0, R]$。 |

---

## 四、“已知 A 求 B”核心公式转换速查链

### 1. 源 $\leftrightarrow$ 场 $\leftrightarrow$ 势 闭环（Chap 19–21）

| 转换方向 | 标准公式 | 适用前提与注意事项 |
| :--- | :--- | :--- |
| **源 $\to \vec{E}$（一般几何）** | $\vec{E} = \displaystyle\int \frac{1}{4\pi\varepsilon_0}\frac{dq}{r^2}\hat{r}$ | 任意静电荷分布（直棒、圆环、圆盘、圆弧）；先判对称消元再积分 |
| **源 $\to \vec{E}$（高对称）** | $\displaystyle\oint \vec{E}\cdot d\vec{S} = \frac{\sum q_{\text{in}}}{\varepsilon_0}$（真空）；$\displaystyle\oint \vec{D}\cdot d\vec{S} = \sum q_{\text{free}}$（介质） | 仅限球、柱、面三类高对称；介质分界面须与对称面/等势面重合 |
| **$\vec{E} \to$ 源（逆向反推）** | $q_{\text{in}}(r) = \varepsilon_0 E(r) S(r)$；$\rho = \varepsilon_0(\nabla\cdot\vec{E})$ | 球对称时 $\rho(r) = \dfrac{1}{4\pi r^2}\dfrac{dq_{\text{in}}}{dr}$ |
| **源 $\to V$（标量叠加）** | $V = \displaystyle\int \frac{dq}{4\pi\varepsilon_0 r}$ | 仅限**有限尺寸**电荷分布且取 $V(\infty) = 0$；$dq$ 须带正负号 |
| **$\vec{E} \to V$（线积分）** | $V(P) = V(P_0) + \displaystyle\int_P^{P_0} \vec{E}\cdot d\vec{l}$ | 普适；分区场强须在交界面分段积分；无限大/长模型选有限参考点 $P_0$ |
| **$V \to \vec{E}$（电势梯度）** | $\vec{E} = -\nabla V = -\left(\dfrac{\partial V}{\partial x}\hat{i} + \dfrac{\partial V}{\partial y}\hat{j} + \dfrac{\partial V}{\partial z}\hat{k}\right)$ | 切勿漏负号；一维轴线公式 $V(x)$ 不可对 $y, z$ 求偏导 |

### 2. 介质与电容器 6 步通用流水线（Chap 22）

$$\text{设自由电荷 } Q_{\text{free}} \xrightarrow{\;\oint \vec{D}\cdot d\vec{S} = q_{\text{free}}\;} \vec{D} \xrightarrow{\;\vec{E} = \frac{\vec{D}}{\varepsilon_0\varepsilon_r}\;} \vec{E} \begin{cases} \xrightarrow{\;V = \int \vec{E}\cdot d\vec{l}\;} V \xrightarrow{\;C = \frac{Q_{\text{free}}}{V}\;} C \xrightarrow{\;U = \frac{Q^2}{2C} = \frac{1}{2}CV^2\;} U \xrightarrow{\text{虚功总账}} F_E, F_{\text{ext}} \\[8pt] \xrightarrow{\;\vec{P} = \varepsilon_0(\varepsilon_r - 1)\vec{E}\;} \vec{P} \xrightarrow{\;\sigma' = \vec{P}\cdot\vec{e}_n\;} \sigma' \xrightarrow{\;\times S_{\text{面}}\;} Q_{\text{bound}} \end{cases}$$

---

## 五、全板块 4 大高频几何模型结论速查（自检与防错锚点）

| 几何模型 | 电场强度 $E$ | 电势 $V$（或电势差 $\Delta V$） | 电容 $C$（真空 $\to$ 满填介质 $\varepsilon_r$） |
| :--- | :--- | :--- | :--- |
| **球对称**（球壳/导体球，半径 $R$，或同心球 $R_1, R_2$） | 球内 $0$；球外 $\dfrac{Q}{4\pi\varepsilon_0 r^2}$<br>（均匀绝缘实心球内 $\dfrac{Qr}{4\pi\varepsilon_0 R^3}$） | 球壳内 $\dfrac{Q}{4\pi\varepsilon_0 R}$；球外 $\dfrac{Q}{4\pi\varepsilon_0 r}$<br>同心球差 $\dfrac{Q}{4\pi\varepsilon_0}\left(\dfrac{1}{R_1}-\dfrac{1}{R_2}\right)$ | 孤立球：$4\pi\varepsilon_0 R$<br>球形电容：$\dfrac{4\pi\varepsilon_0\varepsilon_r R_1 R_2}{R_2 - R_1}$ |
| **柱对称**（长直圆柱/同轴电缆，半径 $a, b$，线密度 $\lambda$） | 柱外 $\dfrac{\lambda}{2\pi\varepsilon_0\varepsilon_r r}$<br>（均匀绝缘实心柱内 $\dfrac{\rho r}{2\varepsilon_0}$） | $V_a - V_b = \dfrac{\lambda}{2\pi\varepsilon_0\varepsilon_r}\ln\dfrac{b}{a}$<br>（不可取 $V(\infty) = 0$） | 圆柱电容：$\dfrac{2\pi\varepsilon_0\varepsilon_r L}{\ln(b/a)}$ |
| **面对称**（大平板，面密度 $\sigma$，面积 $A$，间距 $d$） | 单绝缘薄板 $\dfrac{\sigma}{2\varepsilon_0}$；金属板外 / 平行板间 $\dfrac{\sigma}{\varepsilon_0\varepsilon_r}$ | $V = Ed = \dfrac{\sigma d}{\varepsilon_0\varepsilon_r}$<br>（不可取 $V(\infty) = 0$） | 平行板：$\dfrac{\varepsilon_0\varepsilon_r A}{d}$ |
| **电偶极子**（$p = ql$，远场 $r \gg l$） | 轴线 $\dfrac{2\vec{p}}{4\pi\varepsilon_0 r^3}$；中垂线 $-\dfrac{\vec{p}}{4\pi\varepsilon_0 r^3}$ | $V = \dfrac{p\cos\theta}{4\pi\varepsilon_0 r^2}$ | 外场受力矩 $\vec{\tau} = \vec{p}\times\vec{E}$，势能 $U = -\vec{p}\cdot\vec{E}$ |

---

## 六、电磁对偶接口预览（直通下一板块 Chap 25–28 磁场与电感）

学完本表后进入 **Chap 25–26（稳恒磁场与磁介质）** 与 **Chap 28（自感与磁能）** 时，以下 6 组公式可直接镜像迁移：

| 静电场（板块 A，Chap 19–22） | 对应稳恒磁场（板块 B/C，Chap 25–28） | 关键对称与差异 |
| :--- | :--- | :--- |
| 库仑微元 $d\vec{E} = \dfrac{1}{4\pi\varepsilon_0}\dfrac{dq}{r^2}\hat{r}$ | 毕奥-萨伐尔 $d\vec{B} = \dfrac{\mu_0}{4\pi}\dfrac{I d\vec{l}\times\hat{r}}{r^2}$ | 同为平方反比；磁场带叉乘 |
| 静电场有源无旋：$\oint \vec{E}\cdot d\vec{S} = q/\varepsilon_0$，$\oint \vec{E}\cdot d\vec{l} = 0$ | 稳恒磁场无源有旋：$\oint \vec{B}\cdot d\vec{S} = 0$，$\oint \vec{B}\cdot d\vec{l} = \mu_0\sum I$ | 高斯面 $\leftrightarrow$ 安培环路 |
| 电偶极子 $\vec{p} = q\vec{l}$，$\vec{\tau} = \vec{p}\times\vec{E}$，$U = -\vec{p}\cdot\vec{E}$ | 磁偶极子 $\vec{p}_m = NI\vec{S}$，$\vec{\tau} = \vec{p}_m\times\vec{B}$，$U = -\vec{p}_m\cdot\vec{B}$ | 形式完全相同 |
| 极化强度 $\vec{P}$ 与束缚电荷 $\sigma' = \vec{P}\cdot\vec{e}_n$ | 磁化强度 $\vec{M}$ 与面磁化电流 $\vec{j}' = \vec{M}\times\vec{e}_n$ | 点乘 $\leftrightarrow$ 叉乘 |
| 电位移 $\vec{D} = \varepsilon_0\vec{E} + \vec{P} = \varepsilon\vec{E}$，$\oint \vec{D}\cdot d\vec{S} = \sum q_{\text{free}}$ | 磁场强度 $\vec{H} = \dfrac{\vec{B}}{\mu_0} - \vec{M} = \dfrac{\vec{B}}{\mu}$，$\oint \vec{H}\cdot d\vec{l} = \sum I_{\text{free}}$ | $\varepsilon_0 \leftrightarrow 1/\mu_0$，$\vec{D} \leftrightarrow \vec{H}$ |
| 电容 $C$，电能 $U_e = \frac{1}{2}CV^2$，密度 $u_e = \frac{1}{2}\vec{D}\cdot\vec{E}$ | 自感 $L$，磁能 $U_m = \frac{1}{2}LI^2$，密度 $u_m = \frac{1}{2}\vec{B}\cdot\vec{H}$ | 均可用场能量反求 $C$ 或 $L$ |
