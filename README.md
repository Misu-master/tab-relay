# TabRelay

TabRelay 让本地程序操作用户已经打开的 Chrome 标签页。用户可以先打开业务页面、登录或填写表单，再让程序在同一个标签页内读取网址、用 XPath 定位元素并执行操作。

## 上游与本地开发

TabRelay 基于 BrowserProxy 进行修改和开发。当前源码导入自 BrowserProxy 0.2.0 的提交 `20dee55e835e01548ae2883759e8258ba3fae4c7`，上游声明采用 MIT 许可证。后续功能和修复直接在当前 TabRelay 项目目录中开发。[BrowserProxy 上游仓库](https://github.com/OtosakaMiotsuki/BrowserProxy) · [基线提交](https://github.com/OtosakaMiotsuki/BrowserProxy/commit/20dee55e835e01548ae2883759e8258ba3fae4c7) · [上游 README](docs/upstream/BrowserProxy-README.md)

- Python SDK 位于 [`src/browserproxy/`](src/browserproxy/)，安装包名和导入名沿用 `browserproxy`。
- Chrome 扩展位于 [`extension/`](extension/)，测试位于 [`tests/`](tests/)。

## 运行当前基线

1. 从项目根目录运行 `python -m pip install .`，需要 Python 3.10 或更高版本。
2. 在 Chrome 的 `chrome://extensions/` 开启开发者模式，选择「加载已解压的扩展程序」，加载当前项目的 `extension/` 目录。
3. 运行下方 Python 示例。在扩展弹窗中使用默认端口 `8765`，点击「连接」。脚本会列出窗口中已有的标签页。

```python
from browserproxy import Browser

browser = Browser()
try:
    browser.connect(timeout=30)
    for tab in browser.get_tabs():
        print(tab.tab_id, tab.title, tab.url)
finally:
    browser.disconnect()
```

## 项目目标

- 复用正在运行的 Chrome 和现有标签页，包括页面上的登录态和当前表单状态。
- 按 DOM 中的元素执行点击和填写。程序使用标签页 ID 和 XPath 指定目标。
- 为 Python 脚本提供可复用的接口。扩展负责浏览器内操作，本地程序负责编排流程。
- 对已授权的目标站点支持重复运行。通过浏览器扩展和本地通信完成控制，Chrome 远程调试可以保持关闭。

## 为什么做 TabRelay

现有的 WorkBuddy + Playwright MCP 扩展模式已经接通，可以验证现有标签页上的 XPath 自动化。Playwright 的手动授权流程可以选择当前标签页，官方 Token 自动授权流程则从一个新空白标签页开始。TabRelay 想解决的是用程序稳定选定已有页面、调用固定的 XPath 操作并获得明确结果。

影刀提供了可参考的工作方式。它公开的 Chrome 接入文档描述了扩展与本地程序之间的 Native Messaging 桥接。当前 TabRelay 沿用 BrowserProxy 的本地 WebSocket 通信，并以 Python SDK 和 Chrome 扩展为首版开发范围。

## 第一版范围

先在 Windows 上验证一套可运行的 Chrome 扩展和本地调用链路，优先覆盖当前标签页的主文档。

| 操作 | 预期结果 |
| --- | --- |
| `list_tabs` | 列出可操作的标签页，返回 ID、标题和 URL。 |
| `find_xpath` | 在指定标签页上查询 XPath，返回匹配数量和必要的元素信息，例如文字和视口矩形。 |
| `click_xpath` | 等待目标出现，在唯一匹配且可执行时点击。 |
| `fill_xpath` | 在指定的可编辑元素中填写内容，并验证输入值。 |

点击和填写都使用显式的 `tabId`。命令只在目标站点已授权、标签页仍有效且元素唯一匹配时执行。匹配为零、多个、超时或页面已切换时，工具返回明确结果，便于脚本判断下一步。

## 当前实现

```text
Python 脚本（browserproxy SDK，监听本地 WebSocket）
            ↕
Chrome Manifest V3 扩展
            ↓
已打开的 Chrome 标签页
```

扩展连接 Python 进程中的本地 WebSocket 服务，用 `chrome.tabs` 列出已有标签页，再按指定标签页 ID 调用 `chrome.scripting`。页面内通过 `document.evaluate()` 解析 XPath。

当前基线已经过 Windows Chrome 本地测试，能够枚举已有标签页并在选中的页面查询、点击和填写。首版仍需实现站点授权、页面切换校验、唯一匹配、操作失败透传和填值回读。

## 验收方式

1. 用户手动打开测试网页并完成一项可见的页面交互，例如展开一段内容或填写一个输入框。
2. 从本地程序列出已有标签页，按标题或 URL 选中测试页。
3. 在同一个标签页上查询 XPath，验证原有页面状态，再执行一次点击和填写。
4. 用不存在和重复匹配的 XPath 验证失败结果，并确认页面切换后旧目标会被重新校验。

## 参考资料

- [影刀自定义浏览器与 Native Messaging 说明](https://www.yingdao.com/yddoc/rpa/zh-CN/711005983856115712)
- [Chrome Tabs API](https://developer.chrome.com/docs/extensions/reference/api/tabs) · [Scripting API](https://developer.chrome.com/docs/extensions/reference/api/scripting) · [Native Messaging](https://developer.chrome.com/docs/extensions/develop/concepts/native-messaging)
- [DOM XPath 标准](https://dom.spec.whatwg.org/#dom-xpathevaluatorbase-evaluate) · [Windows 命名管道](https://learn.microsoft.com/en-us/windows/win32/ipc/named-pipes)
- [WorkBuddy 连接器](https://open.workbuddy.cn/docs/connector) · [Playwright 扩展授权说明](https://github.com/microsoft/playwright/tree/main/packages/extension#bypassing-the-connection-approval-dialog)
