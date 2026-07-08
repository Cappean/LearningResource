# Git版本控制与协作流程（Git Version Control and Collaboration Workflow）

> 📌 **适用版本**：Git 2.x 通用；GitHub、GitLab、Gitee 等平台概念相近，命令以本地 Git 为准。
> 🎯 **学习优先级**：必学：几乎所有 Java 团队都用 Git 管理代码，分支、提交、合并和冲突处理是协作开发的基本能力。
> 📖 **前置要求**：建议先看 21_开发规范、CheckStyle与提交规范.md；需要会使用命令行并理解项目目录、源码文件和提交规范。

---

## 1. Git 与 GitHub 区别（Git and GitHub）

> 💡 **为什么需要区分 Git 与 GitHub？**

初学者经常把“会用 GitHub 网页”误认为“会 Git”。实际开发中，Git 是版本控制系统（Version Control System），负责在本地记录文件历史；GitHub 是代码托管平台（Hosting Platform），负责远程仓库、Pull Request、Issue、权限和协作界面。

### 怎么用

先在本地用 Git 管理仓库，再把仓库推送到 GitHub、GitLab 或 Gitee。没有网络时，Git 仍然能提交、创建分支、查看历史和回退；只有推送、拉取、Pull Request、权限管理等操作需要远程平台。

GitHub 不是唯一选择。企业常用 GitLab 做私有部署，国内团队可能使用 Gitee。选型上，个人开源项目优先 GitHub；公司内网和强权限流程优先 GitLab；教学或国内访问便利可以选 Gitee。补充来源：对照 Git 官方文档、Pro Git book 和 GitHub Docs 补充本地版本控制与托管平台边界。

### 试一试

```bash
# 示例：确认本机安装的是 Git 工具
git --version # 查看 Git 客户端版本
git config --global user.name "Tom" # 设置提交作者名称
git config --global user.email "tom@example.com" # 设置提交作者邮箱
git config --global --list # 查看全局配置
# 预期输出：包含 user.name=Tom 和 user.email=tom@example.com
```

### ⚠️ 常见坑

- **坑 1：以为 GitHub 上删除文件等于本地删除** — 本地和远程是两个仓库；正确做法是通过 pull/push 同步历史。
- **坑 2：没有配置用户名和邮箱就提交** — 历史记录作者混乱；正确做法是首次使用时配置 `user.name` 和 `user.email`。
- **坑 3：把平台功能当 Git 命令** — Pull Request 不是 Git 命令；正确做法是理解 Git 负责版本历史，平台负责协作流程。

## 2. 工作区（Working Tree）

> 💡 **为什么需要工作区？**

Git 不是简单地“保存文件”，它把文件变化分成工作区（Working Tree）、暂存区（Staging Area）和本地仓库（Repository）。理解这三层后，才能知道 `git add`、`git commit`、`git restore` 分别改的是哪一层。

### 怎么用

工作区是你正在编辑的文件；暂存区是准备进入下一次提交的变更；本地仓库是已经提交的历史。常见流程是：修改文件，用 `git status` 看状态，用 `git add` 放入暂存区，用 `git commit` 生成提交。

`git status` 是最常用的安全命令，任何不确定时都先看状态。`git diff` 查看工作区和暂存区差异，`git diff --cached` 查看暂存区和最近提交差异。

### 试一试

```bash
# 示例：观察工作区到提交的流程
mkdir git-demo # 创建演示目录
cd git-demo # 进入演示目录
git init # 初始化本地仓库
echo "hello" > README.md # 创建说明文件
git status --short # 查看短状态，预期看到 ?? README.md
git add README.md # 把文件加入暂存区
git commit -m "docs: add readme" # 提交到本地仓库
git status --short # 预期输出为空，表示没有待提交变更
```

### ⚠️ 常见坑

- **坑 1：修改后直接 commit 但没 add** — Git 不会提交未暂存的变化；正确做法是先 `git status` 再 `git add`。
- **坑 2：误以为 add 会上传远程** — `add` 只影响暂存区；正确做法是 commit 后再 push。
- **坑 3：看不懂状态信息就乱 reset** — 容易丢失工作区修改；正确做法是先用 `git diff` 确认变化。

## 3. 分支（Branch）

> 💡 **为什么需要分支？**

分支（Branch）让不同任务在同一个仓库里并行推进。修复线上 bug、开发新功能、试验方案可以放在不同分支，避免所有人直接改主分支导致历史混乱。

### 怎么用

主分支常叫 `main` 或 `master`，功能分支常叫 `feature/order-create`，修复分支常叫 `fix/login-token`。创建并切换分支可以用 `git switch -c feature/order-create`；查看分支用 `git branch`；切回主分支用 `git switch main`。

分支本质上是指向提交的可移动指针，不是复制一份完整项目。创建分支成本很低，所以团队通常要求一个任务一个分支，再通过合并请求（Merge Request, MR）或 Pull Request（PR）进入主分支。

### 试一试

```bash
# 示例：创建功能分支
git switch -c feature/hello # 创建并切换到新分支
echo "feature" > feature.txt # 新增功能文件
git add feature.txt # 暂存文件
git commit -m "feat(demo): add feature file" # 提交功能变更
git branch --show-current # 输出：feature/hello
```

### ⚠️ 常见坑

- **坑 1：长期在 main 上直接开发** — 主分支容易不稳定；正确做法是新任务创建独立分支。
- **坑 2：分支命名随意** — 评审者难以判断用途；正确做法是使用 `feature/`、`fix/`、`hotfix/` 等前缀。
- **坑 3：功能分支长期不更新** — 合并时冲突变多；正确做法是定期从目标分支同步最新代码。

## 4. 提交、推送与拉取（Commit, Push and Pull）

> 💡 **为什么需要提交、推送与拉取？**

提交（Commit）记录本地历史，推送（Push）把本地提交同步到远程，拉取（Pull）把远程变化同步到本地。三者对应不同方向，混淆后容易出现“我本地有代码但别人看不到”或“远程更新了我本地没有”的问题。

### 怎么用

标准顺序通常是：本地修改，`git add`，`git commit`，`git pull --rebase` 同步远程最新历史，再 `git push`。如果是第一次推送分支，需要设置上游分支：`git push -u origin feature/hello`。

`git pull` 等价于拉取远程历史并整合到当前分支，默认可能产生 merge commit；`git pull --rebase` 会把本地提交临时移开，再放到远程最新提交之后，历史更线性。团队要统一策略，不要有人用 merge、有人用 rebase 导致历史风格混乱。

### 试一试

```bash
# 示例：提交后推送到远程分支
git remote -v # 查看远程地址
git add README.md # 暂存 README 变化
git commit -m "docs: update readme" # 创建本地提交
git pull --rebase origin main # 基于远程 main 更新本地历史
git push origin HEAD # 推送当前分支到同名远程分支
# 预期效果：远程平台能看到本次提交
```

### ⚠️ 常见坑

- **坑 1：未拉取就直接推送** — 远程有新提交时会被拒绝；正确做法是先 pull/rebase 再 push。
- **坑 2：把未完成代码推到共享主分支** — 影响别人构建；正确做法是推到个人功能分支。
- **坑 3：不了解 HEAD** — `HEAD` 表示当前检出的提交或分支；正确做法是先用 `git branch --show-current` 确认当前位置。

## 5. 回退与重置（Revert and Reset）

> 💡 **为什么需要回退与重置？**

开发中一定会提交错误代码。回退（Revert）和重置（Reset）都能处理错误历史，但语义不同：`revert` 新增一个反向提交，适合已推送共享分支；`reset` 移动分支指针，适合本地未共享提交。

### 怎么用

`git revert <commit>` 会保留历史并生成一个撤销提交，是团队协作中更安全的方式。`git reset --soft HEAD~1` 撤销最近一次提交但保留暂存区；`git reset --mixed HEAD~1` 撤销提交并保留工作区；`git reset --hard HEAD~1` 会丢弃提交和工作区变化，必须极谨慎。

横向对比：已推送到远程并被别人拉取的提交，优先 `revert`；只在自己本地、确认无人依赖的提交，可以 `reset`；只是想撤销某个文件的工作区修改，可以用 `git restore`，不要上来就 `reset --hard`。

### 试一试

```bash
# 示例：用 revert 安全撤销最近提交
git log --oneline -1 # 查看最近一次提交哈希
git revert HEAD --no-edit # 创建一个反向提交撤销最近提交
git log --oneline -2 # 查看最近两条历史
# 预期输出：第一条是 Revert，第二条是被撤销的提交
```

### ⚠️ 常见坑

- **坑 1：在共享分支 reset 后强推** — 会改写别人已经拉取的历史；正确做法是共享分支优先 revert。
- **坑 2：不知道 hard 会丢工作区** — 未提交修改可能消失；正确做法是先 `git status`，必要时 `git stash`。
- **坑 3：把 revert 当删除历史** — revert 不删除原提交；正确做法是理解它是新增反向提交。

## 6. 合并与冲突（Merge and Conflict）

> 💡 **为什么需要合并与冲突处理？**

多人同时修改同一项目时，分支最终要合回主线。Git 能自动合并不同文件或不同位置的修改，但同一位置被不同分支修改时就会产生冲突（Conflict），需要人判断保留哪部分逻辑。

### 怎么用

合并分支使用 `git merge feature/hello`。如果出现冲突，Git 会在文件中写入 `<<<<<<<`、`=======`、`>>>>>>>` 标记。处理步骤是：打开文件，理解两边逻辑，改成最终正确内容，删除冲突标记，运行测试，`git add` 冲突文件，再 `git commit` 完成合并。

Merge 和 Rebase 都能整合分支。Merge 保留分支分叉历史，适合公开协作和保留上下文；Rebase 让历史线性，适合个人分支同步主分支。不要在别人已经基于其开发的公共分支上随意 rebase。

### 试一试

```bash
# 示例：合并功能分支到 main
git switch main # 切换到主分支
git merge feature/hello # 合并功能分支
git status --short # 查看是否存在冲突文件
git log --oneline --graph -5 # 查看最近历史图
# 预期效果：无冲突时 main 包含 feature/hello 的提交
```

### ⚠️ 常见坑

- **坑 1：冲突时只保留自己的代码** — 可能删除别人功能；正确做法是理解两边意图后整合。
- **坑 2：忘记删除冲突标记** — 编译或运行会失败；正确做法是提交前搜索 `<<<<<<<`。
- **坑 3：冲突解决后不跑测试** — 合并结果可能语义错误；正确做法是至少运行相关单元测试和构建。

## 7. 标签（Tag）

> 💡 **为什么需要标签？**

提交哈希不容易记，分支又会移动。标签（Tag）用于给某个稳定提交打上固定名字，例如 `v1.0.0`，方便发布、回滚、生成镜像和查找版本。

### 怎么用

轻量标签只是一个名字，附注标签（Annotated Tag）包含作者、时间和说明，发布版本建议使用附注标签。常用命令是 `git tag -a v1.0.0 -m "release v1.0.0"`，再用 `git push origin v1.0.0` 推送到远程。

版本号建议遵循语义化版本（Semantic Versioning, SemVer）：主版本.次版本.修订号，例如 `1.4.2`。破坏兼容升级主版本，新增兼容功能升级次版本，修复 bug 升级修订号。

### 试一试

```bash
# 示例：给当前提交打发布标签
git tag -a v1.0.0 -m "release v1.0.0" # 创建附注标签
git tag --list "v1.*" # 查看 v1 系列标签
git show v1.0.0 --stat # 查看标签指向的提交摘要
# 预期输出：能看到 v1.0.0 标签和对应提交信息
```

### ⚠️ 常见坑

- **坑 1：只在本地打标签不推送** — CI 或同事看不到版本；正确做法是显式 `git push origin <tag>`。
- **坑 2：随意移动已发布标签** — 发布物和源码对应关系被破坏；正确做法是发布标签不可变。
- **坑 3：标签命名无规则** — 自动化脚本难以识别；正确做法是统一 `v主.次.修订`。

## 8. cherry-pick（Cherry Pick）

> 💡 **为什么需要 cherry-pick？**

有时一个 bug 修复已经提交到开发分支，但线上维护分支也急需这个修复，不能把整个开发分支都合过去。cherry-pick 可以只挑选某一个或几个提交应用到当前分支。

### 怎么用

先切换到目标分支，再执行 `git cherry-pick <commit>`。如果有冲突，处理方式和 merge 类似：解决冲突、`git add`、`git cherry-pick --continue`。如果发现挑错了，可以 `git cherry-pick --abort` 回到操作前。

cherry-pick 会生成新的提交哈希，因为它是在另一个分支上重新应用同样的变更。适合热修复、跨版本补丁，不适合长期替代正常合并，否则历史会出现大量重复提交。

### 试一试

```bash
# 示例：把一个修复提交挑到维护分支
git switch release/1.0 # 切换到维护分支
git cherry-pick abc1234 # 应用指定修复提交
git log --oneline -1 # 查看新生成的提交
# 预期效果：release/1.0 获得同样修复但提交哈希可能不同
```

### ⚠️ 常见坑

- **坑 1：连续 cherry-pick 大量提交** — 容易遗漏依赖提交；正确做法是需要整条功能时使用 merge。
- **坑 2：挑选提交前不看 diff** — 可能带入不需要的改动；正确做法是先 `git show <commit>`。
- **坑 3：冲突后直接跳过** — 修复可能不完整；正确做法是理解冲突并运行测试。

## 9. Git Flow（Git Flow）

> 💡 **为什么需要 Git Flow？**

当团队同时做新功能、发布准备和线上修复时，只靠 `main` 一个分支会混乱。Git Flow 是一种分支模型（Branching Model），通过 `main`、`develop`、`feature`、`release`、`hotfix` 区分不同阶段。

### 怎么用

经典 Git Flow 中，`main` 保存生产版本，`develop` 保存下一版本集成结果，功能从 `develop` 拉 `feature/*`，发布准备从 `develop` 拉 `release/*`，线上紧急修复从 `main` 拉 `hotfix/*`，修复后合回 `main` 和 `develop`。

Git Flow 不是唯一标准。小团队和持续交付项目常用 GitHub Flow：只有 `main` 和短生命周期功能分支，合并后立即部署。选型上，版本发布周期长、需要维护多个版本时用 Git Flow；Web 服务持续发布、团队小且自动化强时用 GitHub Flow 或 trunk-based development。

### 试一试

```bash
# 示例：按 Git Flow 创建功能分支
git switch develop # 切换到开发集成分支
git pull --rebase origin develop # 同步远程 develop
git switch -c feature/payment-check # 创建支付校验功能分支
git branch --show-current # 输出：feature/payment-check
```

### ⚠️ 常见坑

- **坑 1：机械套用 Git Flow** — 小团队会增加无谓分支成本；正确做法是根据发布节奏选择分支模型。
- **坑 2：release 分支长期开发新功能** — 发布分支变成第二个 develop；正确做法是 release 只做修复和版本准备。
- **坑 3：hotfix 不合回 develop** — 后续版本会丢失线上修复；正确做法是 hotfix 同时回合主线和开发线。

## 10. SVN（Subversion）

> 💡 **为什么需要了解 SVN？**

虽然现代 Java 团队更多使用 Git，但一些传统企业、旧系统或交付项目仍可能使用 SVN（Subversion）。了解 SVN 能帮助你接手老项目，也能理解集中式版本控制和分布式版本控制的差异。

### 怎么用

SVN 是集中式版本控制系统（Centralized Version Control System），核心历史主要在服务器上。本地通常检出工作副本，提交直接进入中央仓库。Git 是分布式版本控制系统（Distributed Version Control System），每个开发者本地都有完整历史，可以离线提交和分支操作。

横向对比：SVN 权限路径控制细、模型简单，适合传统集中管理；Git 分支轻量、离线能力强、生态现代，适合频繁协作和开源。当前新项目通常优先 Git，SVN 作为历史系统保留。是否迁移要看历史体量、权限模型、CI 改造成本和团队熟悉度。

### 试一试

```bash
# 示例：查看 SVN 工作副本状态
svn --version --quiet # 查看 SVN 客户端版本
svn status # 查看当前工作副本变化
# 预期输出：若不在 SVN 工作副本中，会提示不是工作副本
```

### ⚠️ 常见坑

- **坑 1：把 SVN 分支当 Git 分支** — SVN 分支通常是目录复制，成本和习惯不同；正确做法是按项目约定操作。
- **坑 2：在 SVN 中离线提交** — SVN 提交依赖服务器；正确做法是联网后再提交。
- **坑 3：迁移到 Git 时丢作者和标签** — 历史追踪困难；正确做法是迁移前制定作者映射和标签策略。

### 进阶说明

SVN 属于需要保留的相关技术。它在新项目中不再是主流首选，落后原因是分支协作和离线能力不如 Git；当前实际开发的替代方案通常是 Git + GitHub/GitLab/Gitee。

## 11. 远程仓库与协作评审（Remote Repository and Code Review）

> 💡 **为什么需要远程仓库与协作评审？**

Git 本地提交只能保护自己的历史，团队协作还需要远程仓库（Remote Repository）保存共享历史。代码评审（Code Review）通过 Pull Request 或 Merge Request 把“能运行”提升到“可维护、可理解、可合并”，是企业开发中连接 Git、规范和质量门禁的关键环节。

### 怎么用

远程仓库通常命名为 `origin`。`git remote -v` 查看远程地址，`git remote add origin <url>` 添加远程，`git fetch origin` 只下载远程历史不自动合并，`git pull` 会下载并整合，`git push` 上传本地提交。初学者要理解远程分支 `origin/main` 不是本地 `main`，它只是本地保存的远程状态快照。

协作流程一般是：从主分支拉最新代码，创建功能分支，提交小步变更，推送到远程分支，发起 PR/MR，等待自动化检查和同伴评审，通过后合并。评审重点不是挑格式毛病，而是确认需求是否实现、边界是否清晰、测试是否覆盖、命名是否表达业务、是否影响安全和性能。补充来源：对照 GitHub Docs、GitLab Docs 和 Pro Git 远程分支章节补充本节，因为原路线写了推送/拉取但没有说明远程分支和评审流程。

### 试一试

```bash
# 示例：查看本地分支和远程跟踪分支
git remote -v # 查看远程仓库地址
git fetch origin # 下载远程最新引用
git branch -vv # 查看本地分支跟踪关系
git log --oneline --decorate -3 # 查看最近提交和引用名
# 预期效果：能看到 origin/main 等远程跟踪分支信息
```

### ⚠️ 常见坑

- **坑 1：把 `origin/main` 当作可直接修改分支** — 它是远程跟踪引用；正确做法是修改本地分支再 push。
- **坑 2：PR 过大** — 评审者难以理解；正确做法是按任务拆成小 PR。
- **坑 3：评审只看能不能跑** — 维护风险被忽略；正确做法是同时检查设计、测试、安全和可读性。

### 进阶说明

主分支保护通常要求：禁止直接 push、必须通过 CI、至少一名评审通过、分支必须基于最新主线。这样可以减少“我本地没问题”但合入后破坏主分支的情况。

## 12. stash 与 reflog（Stash and Reflog）

> 💡 **为什么需要 stash 与 reflog？**

开发中经常遇到临时切分支、拉取代码但当前工作没做完的情况。`git stash` 可以临时保存未提交修改；`git reflog` 记录 HEAD 和分支指针移动历史，是误 reset、误 rebase 后找回提交的重要线索。

### 怎么用

`git stash push -m "work in progress"` 保存当前未提交修改，`git stash list` 查看列表，`git stash pop` 恢复并删除最近一条 stash，`git stash apply` 恢复但保留 stash。stash 适合短期临时保存，不应当当作长期备份。

`git reflog` 会记录本地引用移动，例如 commit、reset、checkout、rebase。找回误删提交时，先 `git reflog` 找到旧提交哈希，再用 `git switch -c rescue <hash>` 创建救援分支。补充来源：对照 Git 官方 `git-stash`、`git-reflog` 文档和常见 Git 故障恢复教程补充本节，因为它们是入门协作中非常实用的安全网。

### 试一试

```bash
# 示例：临时保存工作区修改
echo "draft" >> README.md # 追加一行临时内容
git stash push -m "draft readme" # 保存未提交修改
git status --short # 预期输出为空或只剩无关文件
git stash list # 预期看到 stash@{0}: On ...
git stash pop # 恢复刚才保存的修改
```

预期效果：stash 后工作区变干净，pop 后 `README.md` 的临时内容恢复。

### ⚠️ 常见坑

- **坑 1：stash 后忘记恢复** — 临时工作丢在列表里；正确做法是切换回来后及时 `stash pop` 或清理。
- **坑 2：把 stash 当长期存档** — 本地损坏或清理会丢失；正确做法是重要工作创建提交或分支。
- **坑 3：不知道 reflog 只偏本地** — 远程不一定有你的 reflog；正确做法是本地误操作后尽快查找并创建救援分支。

### 进阶说明

`git restore`、`git switch`、`git reset` 是现代 Git 推荐的职责更清晰命令：restore 偏恢复文件，switch 偏切换分支，reset 偏移动提交指针。旧教程中的 `checkout` 仍可用，但初学者更建议学习这些新命令。

## 13. .gitignore 与 Git Hook（Git Ignore and Git Hook）

> 💡 **为什么需要 .gitignore 与 Git Hook？**

Git 会记录你告诉它记录的文件，但并不是项目目录里的所有文件都应该提交。编译产物、IDE 本地配置、日志、临时文件、密钥和环境变量文件进入仓库后，会让仓库变脏，甚至造成安全事故。`.gitignore` 用来忽略不该提交的文件，Git Hook（钩子）用来在提交、推送等动作前后自动执行脚本。

### 怎么用

`.gitignore` 文件放在仓库根目录，按行写忽略规则。Java 项目常忽略 `target/`、`build/`、`.idea/` 的部分本地文件、`*.log`、`.env`、临时目录等。已经被 Git 跟踪的文件，后来加入 `.gitignore` 不会自动停止跟踪，需要用 `git rm --cached <file>` 从索引中移除，但保留本地文件。

Git Hook 位于 `.git/hooks` 目录，常见钩子包括 `pre-commit`、`commit-msg`、`pre-push`。团队里通常不直接依赖每个人手工复制 hook，而是使用 Husky、pre-commit 框架或构建脚本统一安装。Hook 适合做快速检查，例如提交信息格式、格式化、单元测试、密钥扫描；耗时很长的全量测试更适合放在 CI。补充来源：对照 Git 官方 `gitignore`、Git Hooks 文档和 GitHub 安全最佳实践补充本节。

### 试一试

```gitignore
# 示例：Java 项目的最小 .gitignore
target/ # 忽略 Maven 构建输出
build/ # 忽略 Gradle 构建输出
*.log # 忽略日志文件
.env # 忽略本地环境变量
.idea/workspace.xml # 忽略 IDEA 个人工作区
```

预期效果：这些文件不会出现在 `git status` 的未跟踪列表中，减少误提交风险。

```bash
# 示例：创建最小 pre-commit hook
printf '#!/usr/bin/env sh\nmvn -q -DskipTests=false test\n' > .git/hooks/pre-commit # 写入提交前脚本
chmod +x .git/hooks/pre-commit # 赋予执行权限
git commit -m "test: run pre commit" # 提交前自动运行测试
# 预期效果：测试失败时提交被中止
```

### ⚠️ 常见坑

- **坑 1：敏感文件已提交后才加入 .gitignore** — 历史中仍然存在；正确做法是立即轮换密钥，并按流程清理历史。
- **坑 2：忽略规则过宽** — 重要配置文件被漏提交；正确做法是先用 `git status --ignored` 检查效果。
- **坑 3：Hook 只存在某个人电脑上** — 团队其他人不会执行；正确做法是用工具或脚本统一安装，并由 CI 兜底。

### 进阶说明

`.gitignore` 负责“不要进入仓库”，但不能替代权限控制和密钥管理。真正的敏感信息应放在环境变量、密钥管理系统或部署平台配置中，不应依赖忽略规则来保证安全。

## 14. rebase 与历史整理（Rebase and History Cleanup）

> 💡 **为什么需要 rebase？**

多人协作时，功能分支经常落后主分支。rebase 可以把当前分支的提交“挪到”目标分支最新提交之后，让历史更线性。它常用于个人功能分支同步主线、合并前整理提交和减少无意义 merge commit。

### 怎么用

最常见用法是先在功能分支执行 `git fetch origin`，再执行 `git rebase origin/main`。如果出现冲突，解决文件后 `git add`，再 `git rebase --continue`；如果不想继续，使用 `git rebase --abort` 回到操作前。交互式 rebase（Interactive Rebase）可以压缩提交、修改提交信息、调整顺序，例如 `git rebase -i HEAD~3`。

rebase 与 merge 的取舍要明确。merge 保留真实分叉历史，适合公共分支和需要保留上下文的合并；rebase 让历史直线化，适合尚未共享或只有自己使用的功能分支。绝对不要随意 rebase 已经被多人基于其开发的公共分支，否则别人本地历史会混乱。补充来源：对照 Git 官方 rebase 文档、Pro Git 分支章节和常见协作规范补充本节。

### 试一试

```bash
# 示例：让功能分支基于最新 main
git switch feature/hello # 切换到个人功能分支
git fetch origin # 获取远程最新提交
git rebase origin/main # 把当前提交放到远程 main 之后
git log --oneline --graph -5 # 查看线性历史
# 预期效果：feature/hello 的提交位于 origin/main 最新提交之后
```

### ⚠️ 常见坑

- **坑 1：rebase 公共分支后强推** — 其他人历史被改写；正确做法是只 rebase 个人分支。
- **坑 2：冲突处理中途慌乱 reset** — 容易丢工作；正确做法是使用 `--continue`、`--abort`、`--skip` 三个明确入口。
- **坑 3：为了历史好看压缩过多提交** — 丢失有用演进信息；正确做法是只整理无意义的临时提交。

### 进阶说明

如果团队要求合并前 squash commit，可以在平台上使用 Squash and merge，也可以本地交互式 rebase 压缩提交。选择哪一种要团队统一，否则历史风格会不一致。

## 15. 分支工作流选型（Branch Workflow Selection）

> 💡 **为什么需要分支工作流选型？**

同样使用 Git，不同团队的分支策略可能完全不同。没有工作流约定时，有人直接推主分支，有人长期维护大分支，有人每次合并都强推，最终会造成发布混乱和历史难以追踪。

### 怎么用

常见工作流包括 Git Flow、GitHub Flow、GitLab Flow 和主干开发（Trunk-Based Development）。Git Flow 分支层级完整，适合版本发布周期长、需要维护 release/hotfix 的项目；GitHub Flow 简洁，适合持续部署的 Web 服务；GitLab Flow 常把环境分支、发布分支和 MR 流程结合；主干开发强调短分支或直接主干提交，依赖强 CI 和特性开关。

选型看四个因素：发布频率、自动化测试能力、线上回滚能力、团队规模。自动化弱、版本周期长时，用更明确的 release 分支更稳；自动化强、服务可灰度可回滚时，短分支和主干开发效率更高。补充来源：对照 Atlassian Git workflow、GitHub Flow、GitLab Flow 和 trunk-based development 官方资料补充本节。

### 试一试

```bash
# 示例：用分支名表达工作流意图
git switch -c feature/user-export # 创建功能分支
git switch -c release/1.4.0 # 创建发布准备分支
git switch -c hotfix/login-timeout # 创建线上修复分支
git branch --list # 查看这些分支名称
# 预期效果：分支名称能直接表达功能、发布或热修复目的
```

### ⚠️ 常见坑

- **坑 1：照搬大厂流程** — 团队自动化和规模不匹配；正确做法是按当前发布能力选择。
- **坑 2：长期功能分支脱离主线** — 合并成本暴涨；正确做法是小步提交、频繁同步。
- **坑 3：没有分支保护** — 任何人都能破坏主分支；正确做法是配置评审、CI 和权限规则。

### 进阶说明

工作流不是一成不变的。团队从手工发布走向持续交付后，可以逐步减少长期分支，增加自动化测试、灰度发布和特性开关，让分支策略服务交付节奏。

## 16. git bisect 问题定位（Git Bisect）

> 💡 **为什么需要 git bisect？**

当一个功能“昨天还正常，今天坏了”，但中间有几十个提交时，人工逐个猜测效率很低。`git bisect` 使用二分查找在历史提交中定位第一个引入问题的提交，非常适合排查回归缺陷。

### 怎么用

使用流程是：执行 `git bisect start`，标记当前坏提交 `git bisect bad`，标记一个已知好提交 `git bisect good <hash>`，然后 Git 会自动切到中间提交。你运行测试或手工验证后，用 `git bisect good` 或 `git bisect bad` 告诉 Git 结果，直到它找出第一个坏提交。结束后执行 `git bisect reset` 回到原分支。

补充来源：对照 Git 官方 bisect 文档和 Pro Git 调试章节补充本节。它不是每天都用的命令，但在复杂仓库中定位回归问题很有价值。

在 Java 项目中，`git bisect` 最好配合自动化测试、启动脚本或最小复现用例。只要能用命令判断“好”与“坏”，定位过程就会比手工翻提交记录可靠得多，也能减少对提交者的主观猜测。定位到坏提交后，还要阅读 diff、关联需求和测试结果，确认根因再修复，不要只按提交作者判断责任。

### 试一试

```bash
# 示例：启动一次 bisect 定位流程
git bisect start # 开始二分定位
git bisect bad HEAD # 标记当前提交是坏的
git bisect good v1.0.0 # 标记 v1.0.0 是好的
git bisect reset # 演示结束后恢复原状态
# 预期效果：Git 在 good 和 bad 之间选择提交供你验证
```

### ⚠️ 常见坑

- **坑 1：没有可靠验证命令** — 判断 good/bad 靠感觉；正确做法是尽量用测试脚本判断。
- **坑 2：结束后忘记 reset** — 停在历史提交上继续开发；正确做法是完成后立即 `git bisect reset`。
- **坑 3：历史中有不可构建提交** — 二分中断；正确做法是用 `git bisect skip` 跳过无法判断的提交。

### 进阶说明

`git bisect run <script>` 可以自动运行脚本判断好坏。只要脚本用退出码表示成功或失败，Git 就能自动完成大部分定位过程。这能显著减少排障时间。

---

### ✅ 你已经学会了什么

- [ ] 我能区分 Git 版本控制系统和 GitHub 代码托管平台。
- [ ] 我能解释工作区、暂存区和本地仓库的区别。
- [ ] 我能用 `git status`、`git add`、`git commit` 完成一次提交。
- [ ] 我能创建、切换和命名 Git 分支。
- [ ] 我能理解提交、推送、拉取的方向和顺序。
- [ ] 我能区分 `git revert` 和 `git reset` 的适用场景。
- [ ] 我能处理合并冲突并删除冲突标记。
- [ ] 我能创建和推送发布标签。
- [ ] 我能用 `cherry-pick` 把单个提交应用到维护分支。
- [ ] 我能说明 Git Flow、GitHub Flow 和简单主干开发的取舍。
- [ ] 我能说明 SVN 与 Git 的差异、现状和替代方案。
- [ ] 我能区分本地分支、远程分支和远程跟踪分支。
- [ ] 我能按功能分支、PR/MR、CI 和评审完成协作提交。
- [ ] 我能用 `git stash` 临时保存和恢复未提交修改。
- [ ] 我能用 `git reflog` 找回误操作前的提交位置。
- [ ] 我能编写 `.gitignore` 忽略构建产物、日志和本地敏感配置。
- [ ] 我能理解 Git Hook 的触发时机，并用它做提交前快速检查。
- [ ] 我能区分 rebase 和 merge 的适用场景，并避免改写公共分支历史。
- [ ] 我能按发布频率、自动化能力和团队规模选择 Git Flow、GitHub Flow 或主干开发。
- [ ] 我能用 `git bisect` 通过二分法定位引入回归缺陷的提交。

### 📚 延伸阅读

- 想深入了解：搜索 "Pro Git book official"
- 想深入了解：搜索 "Git documentation git-scm"
- 想深入了解：搜索 "GitHub Flow official"
- 想深入了解：搜索 "GitHub pull request code review"
- 想深入了解：搜索 "git reflog official documentation"
- 想深入了解：搜索 "gitignore official documentation"
- 想深入了解：搜索 "githooks official documentation"
- 想深入了解：搜索 "git rebase official documentation"
- 想深入了解：搜索 "trunk based development official"
- 想深入了解：搜索 "git bisect official documentation"
- 想深入了解：搜索 "Apache Subversion book"
- 相关知识点：提交规范（见 21_开发规范、CheckStyle与提交规范.md）
