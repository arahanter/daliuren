# MCP 服务交付与验收（2026-10-25）

按 m04829 的定案（**D1 = stdio、D2 = 带人设、D3 = 独立数据包、D4 = 技能与 MCP 双轨**），
把大六壬工具链做成 MCP 服务，并打了可独立分发的数据包。

一句话结论：**能跑、自证过、包能独立启动；DSH 真正拉起这一步未实测**（本机没装
`@deepseek-ai/dsh-mcp-client`，只给了配置片段）。

---

## 一、交付物

| 位置 | 内容 |
|---|---|
| `daliuren-bifa\mcp_server\` | `core.py`、`tools_pan.py`、`tools_cite.py`、`tools_zhanli.py`、`server.py` |
| `daliuren-bifa\tools\mcp_probe.py` | 真子进程 JSON-RPC 冒烟（27 项） |
| `daliuren-bifa\tools\build_mcp_pack.py` | 打独立包，打完当场 check＋probe |
| `daliuren-bifa\tests\test_mcp_tools.py` / `test_mcp_protocol.py` | 20 条纯函数测试 / 协议测试（无 SDK 自动 skip） |
| `dist\daliuren-mcp\` | **独立数据包**：56,363,398 B / 58 文件 |
| `dist\daliuren-mcp-v1.1.0.zip` | 分发用压缩包（v0.19 重建，含 `duanke`）：22,712,199 B，48 entries，sha256 `0acd1ec3ffced98c3a92a6d3589a12b889e04efb307a1f8a317541af5d266094`；旧版 v1.0.0 保留 |

数据包内 count：书 21 本、切片 25,784 段、规则 100 条、占类索引 903 行、课体 37 名（含出处 37 条）。

## 二、六个工具

| 工具 | 作用 | 关键约束 |
|---|---|---|
| `paipan` | 传干支/月将起盘，或传原文课盘解析 | 起盘给了日干时会补「推定」标记 |
| `bifa_judge` | 一百法三层机判（命中/提示/待人工核） | 推定盘自动把 9 条依赖规则降为提示，并回 `assumed_note` |
| `cite_book` | 原典引证 | 带书名、卷、行号；单条引文 ≤200 字，超长截断并标 `truncated` |
| `keti_lookup` | 课体判据、出处、课例、是否已机判 | 未知名给相近建议，不硬编 |
| `zhanli_find` | 按占类/课体/三传查可引占例 | 21 类；默认排除「未定类」；`need_partner` 只取有可比案的 |
| `library_status` | 书库与版本状态自检 | 副本哈希不一致会明说 |

另：资源 `daliuren://prompt/v10.3`（36,231 B 人设全文）、prompt `duanke_brief`（断课任务模板）。
工具在客户端里通常显示为 `mcp__<serverName>__<tool>`。

## 三、怎么跑

```bash
# 仓库里
python mcp_server/server.py                 # stdio
python mcp_server/server.py --check         # 自检（数据/工具/人设能不能加载）
python mcp_server/server.py --print-config  # 打印配置片段
python mcp_server/server.py --http --port 8765

# 独立包里
python mcp_server/server.py --check
python tools/mcp_probe.py --root .
```

stdio 配置（DSH 侧 cordis 片段，`--print-config` 可生成；`command` 换成自己的 python 路径）：

```yaml
- insert:
    - id: daliuren
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: daliuren
        transport: stdio
        command: 'C:\...\python.exe'
        args: ['G:\...\dist\daliuren-mcp\mcp_server\server.py']
        cwd: 'G:\...\dist\daliuren-mcp'
        failOnStartupError: true
```

## 四、验收（可复跑）

| 项目 | 命令 | 结果 |
|---|---|---|
| 单元测试 | `python -m unittest discover -s tests -t .` | **122 条 OK**（原 100 + MCP 20 + 协议 2） |
| 回归闸门 | `python tools\gates.py` | **21/21 PASS**（新增 G21「MCP 服务」） |
| 协议冒烟 | `python tools\mcp_probe.py` | **27 项 PASS**（握手/工具表/机判/引文/资源/prompt/错误路径/stdout 干净/退出码） |
| 包内自检 | `dist\daliuren-mcp` 内 `--check` 与 `probe --root .` | 均 rc 0 |
| 确定性 | 锚点课（壬申日戌时） | 参数起盘与原文解析**机判完全一致**：命中 59/86/88，提示 3/68 |

## 五、这一轮抓出并修掉的 6 个 bug（复查的实质产出）

1. `tools_zhanli.py` 把 `partners`（int）当列表 `len()` → TypeError。
2. `core.prompt_path()` 缺失 → 仓库模式副本哈希为空；补了四段回退路径。
3. `mcp_probe.py` 自身三处断言错：人设按字符数而非字节数、资源 URI 写成 `V10.3`、未知工具 FastMCP 返回 `isError` 而非 JSON-RPC error。
4. `core.build()` 在 `case_text` 模式用空参数**抹掉**已解析的 `benming/xingnian/event` → 第 3 法丢命中。改为只在显式传参时覆盖。
5. `tools/stress_test.py::build_pan` **时干硬编码为「甲」**：壬申日戌时应为庚戌、时空寅卯，旧值算成甲戌、空申酉（任何引用时空的规则与展示都错）。改按五鼠遁 `hour_gan(day_gan, hour_zhi)` 计算；改后 21 道闸门数字**全部不变**（567/0/0/0/0.3084/0.8543/379/0.9097/37/3），说明只纠错未扰动回归。
6. `src/pan.py::parse_text` 一行只认一个标签，`本命：戊子　行年：甲子` 的行年被并进本命值、`xingnian` 永空。改为按标签位置切片（`re.finditer` 取所有 `标签：` 再取值），锚点课现在 `行年=甲子`。

## 六、已知边界（必须说清）

- **DSH 拉起未实测**：`dsh-mcp-client` v0.2.1-rc.2 在 app.asar 内但本机 profile 未安装；配置片段按包内帮助文本写，装插件后即可接。
- **stdio 受沙箱限制**：workspace-write 会话的前台子进程会 0xC0000142（已单独归因），MCP 客户端若在该模式下 spawn 服务会起不来；要么客户端进程本身在完全权限下，要么改用 `--http`。
- **包内 zhconv 告警** `pkg_resources`：`requirements-mcp.txt` 已写 `zhconv>=1.4.3` + `setuptools>=68`；不装也能跑（只有繁简归一相关的少量路径会退化）。
- **引文只截 200 字**：要看长段原文请用 `cite_book` 的分页/或直接读 `library`。
- **占类索引有「未定类」**：`zhanli_find` 默认排除，避免把未定类的例子当主库引。
- **推定参数**：MCP 起盘不传年/月时按子年子月补齐并标「推定」，与古籍重建课例口径一致。

## 七、下一步（可选）

1. 装 `@deepseek-ai/dsh-mcp-client` 后用一个隔离 profile 真接一次，把 `--print-config` 的输出贴进去验收。
2. 给 `zhanli_find` 加「按类神」过滤（现只有占类/课体/三传）。
3. 包瘦身：`library/index.sqlite` 52 MB 占绝对多数，可改为首次运行用 `books/` 重建（包可降到 ~12 MB），代价是首启多 5 秒。
