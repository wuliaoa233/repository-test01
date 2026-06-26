# 抽奖系统 API 自动化测试

## 项目简介

本项目基于 pytest 框架对抽奖系统后端接口进行自动化测试，覆盖登录、活动列表、活动详情、奖品创建、中奖记录查询等核心业务接口。

## 项目结构

```
lotterysystem-APIautotest/
├── cases/                       # 测试用例层
│   ├── test_login.py            # 登录接口
│   ├── test_activitylist.py     # 活动列表接口
│   ├── test_activitydetail.py   # 活动详情接口
│   ├── test_createprize.py      # 创建奖品接口
│   └── test_winningrecordsdetail.py  # 中奖记录查询接口
├── utils/                       # 工具层
│   ├── request_util.py          # HTTP 请求封装
│   ├── yaml_util.py             # YAML 数据读写
│   └── logger_util.py           # 日志工具
├── data/                        # 测试数据
│   └── data.yaml                # 跨用例共享数据（token、activityId）
├── allure-results/              # Allure 原始结果（pytest 生成）
├── allure-reports/              # Allure HTML 报告（allure generate 生成）
├── pytest.ini                   # pytest 配置
└── requirements.txt             # 依赖列表
```

## 技术栈

### 核心依赖

| 技术 | 版本 | 用途 |
|------|------|------|
| Python | 3.12 | 开发语言 |
| pytest | 8.3.2 | 测试框架 |
| requests | 2.31.0 | HTTP 客户端，发送 GET/POST 请求 |
| jsonschema | 4.23.0 | JSON Schema 结构校验 |
| PyYAML | 6.0.1 | YAML 文件读写，跨用例数据传递 |
| allure-pytest | 2.13.5 | 可视化测试报告 |

### pytest 核心特性

| 特性 | 说明 | 示例 |
|------|------|------|
| `@pytest.mark.parametrize` | 数据驱动测试，一套逻辑 + 多组数据 | 登录多组账号密码、异常 activityId |
| `@pytest.mark.order(n)` | 控制用例执行顺序 | 登录(order=1) → 活动列表(order=2) → 详情，保证 token 先行 |
| `-vs` | 命令行参数，Verbose + 不捕获 stdout | 便于查看接口请求/响应日志 |
| `--alluredir` | 指定 Allure 结果输出目录 | `pytest --alluredir=allure-results` |

### 校验体系

| 方式 | 用途 |
|------|------|
| `jsonschema.validate()` | 校验响应 JSON 的字段类型、必填项、嵌套结构 |
| `assert` | 校验 `status_code`、`code`、`msg`、`token` 格式等关键字段值 |
| `re.match()` | 正则校验 token 格式（长度 ≥100 非空白字符） |

### 数据管理

通过 `utils/yaml_util.py` 实现跨用例的数据传递：

- **写入**：登录成功后将 `user_token` 写入 `data/data.yaml`
- **读取**：后续接口从 `data.yaml` 读取 token，放入请求头 `{"user_token": token}` 进行鉴权
- **联动**：活动列表接口提取 `activityId` 写入 yaml，活动详情接口读取使用

### 请求封装

`utils/request_util.py` 封装了 `get()` 和 `post()` 方法，自动记录：

- 请求 URL 和参数
- 响应状态码和内容

支持 `json=`（JSON body）、`params=`（query string）、`files=`（文件上传）三种传参方式。

### 日志系统

`utils/logger_util.py` 实现按级别分流输出：

- `YYYY-MM-DD.log` — 全量日志
- `YYYY-MM-DD-info.log` — INFO 级别
- `YYYY-MM-DD-err.log` — ERROR 级别

通过自定义 `logging.Filter` 实现日志分流，`StreamHandler` 已注释可按需开启控制台输出。

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置被测服务地址

编辑 `utils/request_util.py` 修改 `host`：

```python
host = "http://101.200.132.203:8080"
```

### 3. 运行测试

```bash
# 运行全部用例
pytest

# 运行指定模块
pytest cases/test_login.py

# 运行指定用例（关键词匹配）
pytest -k "test_login_success"
```

### 4. 生成 Allure 报告

```bash
# 运行测试并生成原始结果
pytest --alluredir=allure-results

# 将原始结果渲染为 HTML 报告
allure generate allure-results -o allure-reports

# 启动本地服务查看报告
allure open allure-reports
```

## 测试用例清单

### 登录接口 (`test_login.py`) — `@pytest.mark.order(1)`

| 用例 | 场景 | 校验点 |
|------|------|--------|
| `test_login_fail` ×7 | 异常登录（错误账号/密码/身份/空值/超长） | `code != 200`，`msg` 匹配期望错误信息 |
| `test_login_success` ×2 | 正常登录（ADMIN 身份） | `code == 200`，`token` 格式校验，写入 yaml |

### 活动列表 (`test_activitylist.py`) — `@pytest.mark.order(2)`

| 用例 | 场景 | 校验点 |
|------|------|--------|
| `test_list_noLogin` | 未登录请求列表 | `status_code == 401` |
| `test_list_login` | 登录后正常请求 | JSON Schema 校验，`code == 200`，提取 `activityId` 写入 yaml |

### 活动详情 (`test_activitydetail.py`)

| 用例 | 场景 | 校验点 |
|------|------|--------|
| `test_detail_noLogin` | 未登录查看详情 | `status_code == 401` |
| `test_detail_login` | 登录后正常请求 | JSON Schema 校验，`code == 200` |
| `test_detail_fail` ×5 | 异常 activityId（中文/数字/字母/负数/超长） | `code == 500` |

### 创建奖品 (`test_createprize.py`)

| 用例 | 场景 | 校验点 |
|------|------|--------|
| `test_add_noLogin` | 未登录创建奖品 | `status_code == 401` |
| `test_add` ×4 | 登录后创建（正常/空名称/空描述/都空） | JSON Schema 校验，成功 `code==200` + `data` 为整数 |

### 中奖记录 (`test_winningrecordsdetail.py`)

| 用例 | 场景 | 校验点 |
|------|------|--------|
| `test_detail_noLogin` | 未登录查询 | `status_code == 401` |
| `test_detail_login_suc` | activityId 存在 | JSON Schema 校验，`code == 200` |
| `test_detail_login_nosuchid` | activityId 不存在 | `code == 200`，`data == []` |
| `test_detail_login_idwrong` | activityId 格式错误 | `code == 500` |

## 常见问题

### Q: 请求返回 `500` 或 `"No static resource"` 错误？

检查 `utils/request_util.py` 中的 `host` 地址是否正确，以及接口路径是否与后端 Controller 的 `@RequestMapping` 一致。

### Q: 登录成功但后续接口报权限错误？

确认 `data/data.yaml` 中 token 不为空，且 `read_yaml()` 的文件名写的是 `data.yaml` 不是 `data.yml`。

### Q: POST 接口返回 `"Required request body is missing"`？

检查是否用了 `requests.post(url, json=data)` 而非 `data=data`，JSON body 需要用 `json=` 参数。
