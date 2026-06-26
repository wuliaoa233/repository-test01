基于 Pytest + Requests + Allure 的接口自动化测试实践

一、项目背景

本文以"抽奖系统"后端接口为例，介绍如何使用 Pytest 框架搭建一套完整的接口自动化测试体系。测试覆盖登录、活动列表、活动详情、奖品创建、中奖记录查询等核心业务接口，实现从数据驱动、响应校验到报告生成的全流程自动化。

二、技术选型

本项目采用以下技术栈：

Python 3.12 作为开发语言，选择 Python 是因为其语法简洁，生态丰富，在测试领域有大量成熟的库和工具可用。

pytest 8.3.2 作为测试框架。pytest 是目前 Python 生态中最主流的测试框架，相比 unittest 具有更简洁的语法和更丰富的插件生态。其 parametrize 机制天然支持数据驱动测试，让我们可以用一组数据自动生成多个用例，避免为每个场景重复编写相似的测试代码。pytest-order 插件还能控制用例执行顺序，解决接口之间的依赖问题。

requests 2.31.0 作为 HTTP 客户端。requests 是 Python 最流行的 HTTP 库，API 简洁直观，json= 参数自动设置 Content-Type 为 application/json，无需手动处理请求头。它还天然支持 multipart/form-data 文件上传，适合测试包含图片上传的接口。

jsonschema 4.23.0 用于 JSON Schema 结构校验。传统的逐个字段 assert 不仅代码冗长，而且容易遗漏字段。JSON Schema 提供了一种声明式的校验方式，我们只需要定义一份"结构契约"，框架就会自动比对响应的每个字段类型、必填项、嵌套结构。如果某个字段缺失或类型错误，validate() 会抛出带有明确路径的 ValidationError，直接定位到问题字段，排查效率远高于手动断言。

PyYAML 6.0.1 用于 YAML 文件读写，解决跨用例数据传递的问题。接口测试中前一个用例的输出往往成为后一个用例的输入，例如登录获得的 token 需要传递给所有需要鉴权的接口，活动列表返回的 activityId 需要传递给活动详情接口。我们使用 YAML 文件作为数据中转站，数据持久化在磁盘上，即使单条用例失败，已有数据仍然可用，调试时也可以手动修改 YAML 文件来覆盖不同场景。

allure-pytest 2.13.5 用于生成可视化测试报告。Allure 是目前业界使用最广泛的测试报告框架之一，生成的 HTML 报告包含用例概览、通过率、严重级别分布、历史趋势图等多个维度，且自动采集 pytest 执行期间的日志作为每个用例的附件，排查失败原因时非常方便。

三、项目结构

项目采用三层分离的架构：用例层 cases、工具层 utils、数据层 data。用例层只关注业务逻辑，HTTP 请求细节和数据处理由工具层封装，这样当底层实现变化时只需要修改工具层，不会影响用例代码。

cases 目录包含五个测试模块：test_login.py 负责登录接口，test_activitylist.py 负责活动列表接口，test_activitydetail.py 负责活动详情接口，test_createprize.py 负责创建奖品接口（含文件上传），test_winningrecordsdetail.py 负责中奖记录查询接口。

utils 目录包含三个工具模块：request_util.py 封装了 get 和 post 方法，自动记录每次请求的 URL、参数、响应状态码和响应内容，同时也是 host 地址的配置入口。yaml_util.py 提供 write_yaml、read_yaml、clear_yaml 三个原子操作，分别负责写入、读取和清空 YAML 文件。logger_util.py 实现按级别分流的日志系统，全量日志、INFO 日志、ERROR 日志分别写入不同文件，通过自定义 logging.Filter 实现日志分流，排查问题时可以精准定位到具体级别。

data 目录下存放 data.yaml 文件，作为跨用例共享数据的存储，包括登录后写入的 user_token 和活动列表提取的 activityId。

pytest.ini 中配置了 addopts = -vs --alluredir allure-results，-v 表示 verbose 详细输出，-s 表示不捕获 stdout 方便查看请求日志，--alluredir 指定 Allure 原始结果的输出目录。

四、核心技术点详解

4.1 数据驱动测试

参数化是自动化测试中最常用的模式之一。同一个测试逻辑，搭配不同的输入数据和期望结果，自动生成多个独立的测试用例，失败互不影响。

以登录接口的异常场景为例，使用 @pytest.mark.parametrize 装饰器，第一个参数是变量名 login，第二个参数是数据列表。列表中每个字典包含 username、password、msg 和 mandatoryIdentity 四个字段。pytest 会自动遍历列表，每组数据作为一个独立用例执行。我们覆盖了七种异常场景：错误的账号和密码、错误的账号但正确的密码、正确的账号但错误的密码、普通用户尝试登录管理员界面、账号和密码都为空、过长的账号、过长的密码。

在断言设计上，对于大多数场景我们采用 msg 字段精确匹配。但对于多字段校验失败的特殊情况（账号密码都为空），Spring Boot 的 @NotBlank 校验返回的 loginName 和 password 错误信息顺序不固定，如果写死全量字符串精确比较，每次字段顺序变化都会导致测试失败。因此我们设计了 msg_contains 子串包含检查模式：在测试数据中用 msg_contains 替代 msg，值为一个关键词列表如 ["密码不能为空！", "手机或邮箱不能为空！"]，断言时遍历检查每个关键词是否出现在返回的 msg 中，不关心顺序。这种灵活断言策略在保持精确度的同时避免了脆性断言。

4.2 用例执行顺序控制

接口测试中存在明显的依赖关系：必须先登录获取 token，后续接口才能携带 token 请求。pytest 默认按文件名和函数名字母序执行，无法满足需求。通过 pytest-order 插件的 @pytest.mark.order(n) 装饰器，我们指定 TestLogin 为 order(1) 最先执行，TestActivitydetail 为 order(2) 紧随其后，确保 token 在依赖接口执行前就已经写入 data.yaml 并可用。

4.3 JSON Schema 结构校验

传统的手动断言不仅代码冗长，而且容易遗漏字段。JSON Schema 提供了一种声明式的校验方式，我们为每个接口的成功响应定义一份 Schema，描述期望的 JSON 结构：顶层类型、必填字段、各字段类型、嵌套对象的内部结构等。

以活动列表接口为例，Schema 定义了顶层 required 为 code、msg、data，data 内部包含 records 数组和 total 整数，records 数组中每个元素必须包含 activityId（整数）、activityName（字符串）、description（字符串）、valid（布尔值）。使用时只需一行 validate(instance=r.json(), schema=self.schema)。如果响应 JSON 不符合 Schema，validate() 会抛出带有完整路径的 ValidationError，例如 On instance['data']['records'][0]['activityId']: 1 is not of type 'string'，直接定位到问题字段。

需要注意的是，Schema 校验适用于成功响应。对于异常场景（code=500），响应通常返回 data: null，此时需要跳过 Schema 校验，否则会因类型不匹配而报错。

4.4 跨用例数据传递

接口测试中前一个用例的输出往往成为后一个用例的输入，我们使用 YAML 文件作为数据中转站。登录成功后，从响应中提取 token，构建 {"user_token": "xxx"} 字典，调用 write_yaml("data.yaml", token) 追加写入文件。后续接口调用 read_yaml("data.yaml", "user_token") 读取 token，放入请求头 {"user_token": token} 进行鉴权。同样的模式用于 activityId：活动列表接口从响应的 data.records[0].activityId 提取活动 ID 写入 YAML，活动详情接口再读取使用。

write_yaml 使用追加模式（mode="a+"）而非覆盖模式，这样每次写入不会清空已有数据。但这也意味着多次运行后 YAML 文件中会累积多条同 key 记录，read_yaml 读取最后一个值，通常不影响使用。如需干净环境，可以在每次运行前调用 clear_yaml 清空文件。

4.5 请求封装与日志

为了避免每个用例中重复编写 requests 调用代码，我们封装了统一的 Request 类。post 方法接收任意的 **kwargs 并透传给 requests.post，这样调用方可以使用 json=、data=、files=、headers= 等所有原生参数。关键在于每次请求前后自动通过 logger 记录四个关键信息：请求 URL、请求参数（含 headers 和 body）、响应状态码、响应内容。这些日志成为 Allure 报告的附件，排查失败原因时只需查看对应用例的日志即可还原完整的请求响应过程。

日志系统按日期和级别分流存储：YYYY-MM-DD.log 是全量日志，YYYY-MM-DD-info.log 只记录 INFO 级别，YYYY-MM-DD-err.log 只记录 ERROR 级别。分流通过自定义 logging.Filter 子类实现，infoFilter 只放行 INFO 级别记录，errFilter 只放行 ERROR 级别记录。这种设计让不同角色的使用者可以按需查看不同级别的日志。

4.6 POST 请求中 data= 和 json= 的区别

这是实际开发中最容易踩坑的地方，也是本文想要重点强调的内容。

requests 库中 data= 参数发送的是 application/x-www-form-urlencoded 格式（表单编码），而 json= 参数发送的是 application/json 格式（JSON 字符串）。对于 Spring Boot 后端，如果 Controller 方法参数使用了 @RequestBody 注解，则必须使用 json= 发送请求，否则后端无法解析表单数据，会返回 500 错误或者 "Required request body is missing" 的提示。

此外，host 地址末尾和接口路径开头的斜杠也需要注意。如果 host 是 "http://101.200.132.203:8080/"（末尾有斜杠），接口路径是 "/password/login"（开头有斜杠），拼接后变成 "http://101.200.132.203:8080//password/login"（双斜杠），可能导致路由匹配失败。建议统一去掉 host 末尾的斜杠。

对于文件上传接口（如创建奖品时需要上传图片），使用 files= 参数。如果同时需要传递 JSON 元数据和文件，multipart 中的 JSON 字段需要用 (None, json.dumps(data), "text/plain") 格式来包装，否则会被当作普通字符串字段处理。

4.7 Allure 测试报告

Allure 的工作流程分为两步：生成原始数据，然后渲染为 HTML 报告。

第一步，pytest 运行时通过 --alluredir 参数将测试结果以 JSON 格式输出到 allure-results 目录。这个目录包含每个用例的 result.json（用例基本信息、状态、耗时）、container.json（测试类/模块层级结构）和 attachment.txt（日志附件）。这些文件是"原料"，不能直接查看。

第二步，使用 Allure 命令行工具读取 allure-results 中的原始 JSON 数据，渲染为完整的 HTML 报告输出到 allure-reports 目录。命令为 allure generate allure-results -o allure-reports。然后使用 allure open allure-reports 启动本地服务器查看报告。

这里需要特别注意两个目录的区别：allure-results 是 pytest 生成的原料，allure-reports 是 allure 生成的成品，两者不可混淆。如果写成 allure generate allure-reports -o allure-reports，相当于把成品当原料再生成一次，是不会报错但结果也不正确的操作。

五、踩坑记录

5.1 GET 和 POST 混用

中奖记录查询接口 /winning-records/show 的 Controller 使用了 @RequestBody 注解接收参数，这意味着它必须接收 POST 请求且参数放在 JSON body 中。最初代码使用了 Request().get() 加 params= 的方式，将参数放在 URL query string 中。服务端收到请求后找不到请求体，返回了 "Required request body is missing" 错误。将 get 改为 post，params=data 改为 json=data 后问题解决。

这个问题的排查思路是：当看到 "Required request body is missing" 这样的错误信息时，第一时间检查 HTTP 方法是否正确，以及参数是通过什么方式传递的。

5.2 JSON Schema 校验错误响应

错误响应（code=500）通常返回 "data": null，而成功响应的 Schema 要求 data 为特定类型（如 array 或 object）。如果在异常场景的测试用例中也调用 validate() 使用成功 Schema，会触发 ValidationError: None is not of type 'array'。解决方案是对于异常场景的测试用例，要么跳过 Schema 校验只做 code 断言，要么为错误响应定义独立的 Schema。

5.3 参数字典定义但未传入

创建了参数字典但忘记传入请求方法，是一个常见的疏忽。例如定义了 params = {"activityId": activityId}，但写成了 Request().get(url=url)，漏掉了 params=params。结果请求中没有携带任何查询参数，服务端可能返回全部数据或报参数缺失错误。

5.4 文件名不一致

data.yaml 和 data.yml 虽然只有一字之差，但文件系统把它们视为完全不同的两个文件。如果代码中写的是 read_yaml("data.yml", "key") 而磁盘上的文件是 data.yaml，会触发 FileNotFoundError。YAML 官方推荐使用 .yaml 扩展名，建议统一使用 .yaml。

5.5 多字段校验错误信息顺序不确定

Spring Boot 的 @NotBlank 等校验注解在多个字段同时不合法时，返回的错误信息中字段顺序是不固定的。这是因为校验框架遍历字段的顺序与 JVM 实现有关，不应该依赖其顺序。对于这类场景，避免使用全量字符串精确匹配，改用子串包含检查或分别断言每个关键错误信息是否存在。

六、总结

本文介绍了一套基于 Pytest 加 Requests 加 Allure 的接口自动化测试方案，核心要点可以归纳为以下六点：

第一，利用 @pytest.mark.parametrize 实现数据驱动测试，一套逻辑覆盖多种场景，减少重复代码。

第二，使用 JSON Schema 替代冗长的手动断言，声明式校验更全面，错误定位更精准。

第三，通过 YAML 文件实现跨用例的数据传递，token 和业务 ID 在用例间无缝流转。

第四，封装统一的 Request 类并集成日志，每次请求自动记录完整的请求和响应信息。

第五，通过 @pytest.mark.order 控制用例执行顺序，保证接口依赖关系正确。

第六，使用 Allure 生成可视化 HTML 报告，用例状态、耗时、趋势一目了然。

这套方案已经过实际项目验证，27 个测试用例覆盖了 5 个接口模块的正常和异常场景，可作为类似项目的参考。
