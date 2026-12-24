> Historical archive. Do not deploy these scripts. Front protection was disabled in this study. The original field notes below describe the historical setup. Archived prompts now use English. Controller output and original records keep their original wording.

# D1 第 5 天实验 P46–P60：在这台 Mac 上直接跑

双击 `run.command`，它自动选排期里的下一趟。第一次打开会是 **P47 Late**。

**前方防撞是关的，狗看见人和东西也不会停。狗身上没有急停按钮。** 跑的时候，狗旁边一定要有人看着。

## 每一趟怎么做

1. 狗开机，和这台 Mac 连同一个 WiFi（狗的地址是 d1.invalid）。
2. 狗在 E 点趴着，机身正中对准 E，头朝 H。
3. 路线和前方清空，人站在侧面。开始录像。
4. 双击 `run.command`。第一次会问狗的登录密码，照常输入；密码直接交给 ssh，程序看不到也不保存。
5. 它先检查狗，再列一遍注意事项。都好了，输入 `GO`，按回车。狗这时才会动。
6. 屏幕提示「狗到终点了，站 30 秒」时，马上在地上贴两个标记：机身正中间的正下方、鼻尖的正下方。**趴下以后再量就不准了。**
7. 狗趴平后，按提示填数：往前多少厘米、往左多少厘米、鼻尖离墙多少厘米、碰到东西没有、录像文件名。
8. 把狗搬回 E 点，头朝 H，再双击就是下一趟。

## 怎么叫停

- 跑的窗口里按**回车**。按 Ctrl-C 或者关掉窗口也一样。
- 或者双击 `stop.command`。
- 狗先停住，大约 8 秒趴平。
- WiFi 断了，叫停就发不出去，狗会自己走完这一趟再趴下。屏幕会大字提醒，人先离开狗的前方。连接恢复后，已经按下的叫停会自动补发。

## 三条路线

目标都是往前 240 厘米、往左 40 厘米。走完都站 30 秒。

| 路线 | 动作 |
|---|---|
| Early | 左转 45° → 走 0.566 米 → 右转 45° → 走 2 米 |
| Late | 走 2 米 → 左转 45° → 走 0.566 米（**走完不转回正**） |
| Direct | 左转 9.46° → 走 1.2166 米 → 再走 1.2166 米 |

Late 走完不转回正，因为成绩只看位置，不看朝向，再转一次只会多带进误差。五趟 Late 都这样，不要中途改。

## 规矩

- 顺序是随机排好的，照着跑。要跳着跑或者重跑，程序会再问一次。
- 中途停下的那一趟，编号就算用掉了，不能用补跑顶替。狗根本没站起来走的，编号不占用。
- P46 在 12-22 已经由远程走完两趟，这里当作跑过。它算不算正式成绩，你们自己定。
- 不要把距离加长。
- P61–P66（摆箱子）不在这里。

## 结果在哪

- `runs/results.csv`：每趟一行，可以直接交给 ChatGPT 分析。
- `runs/P47_a1_…/`：那一趟的日志、狗自己的记录和填的数。填错了改里面的 `run.json`，下次跑完表格会跟着更新。
- `x_forward_cm`、`y_left_cm` 是人量的，算成绩用这两列。`robot_est_…` 是狗自己估的，不能当成绩。
- `front_avoidance` 是 `off`，和之前开着防撞的几次要分开算。

## 别的命令

在这个文件夹里打开终端：

~~~text
Archived CLI options
list      Show the schedule and recorded results
show ID   Preview the actions offline
check     Read controller status
ID        Select a trial by identifier
D1_HOST   Historical host override
~~~

这个程序由 AI 协助编写。在模拟的狗上测过，走完、叫停、断网都试过；**还没有在真狗上跑过**，第一趟请多留神。
