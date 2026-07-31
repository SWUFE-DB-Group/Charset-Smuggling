# Charset Study

这个目录包含 JavaScript、Python、Java、PHP、Ruby、.NET 和 iconv 的字符编码探测实现，以及映射比较脚本。

以下命令均在 `charset-study` 目录中执行。生成器会把输出文件写入各自的语言目录。

## 生成 GBK 字符映射

```sh
(cd javascript && node encoding_tool.js --encoding gbk --mode chars)
(cd python && python3 encoding_tool.py --encoding gbk --mode chars)

(cd java && javac EncodingTool.java && java EncodingTool --encoding gbk --mode chars)

(cd php && php encoding_tool.php --encoding gbk --mode chars)
(cd ruby && ruby encoding_tool.rb --encoding gbk --mode chars)

(cd dotnet && dotnet run -- --encoding gbk --mode chars)

(cd iconv && make && ./iconv_tool --encoding gbk --mode chars)
```

每条命令都会生成对应的 `GBK-CHARS.txt`。

运行环境要求：

- JavaScript：Node.js，并且 `TextDecoder` 支持所测试的编码。
- PHP：需要 `mbstring` 扩展。
- .NET：项目目标框架为 .NET 10。
- iconv：需要 C 编译器以及系统的 iconv 实现。

## 生成字节集合

把 `--mode chars` 改为 `--mode sets`：

```sh
(cd python && python3 encoding_tool.py --encoding gbk --mode sets)
```

会生成：

- `GBK-S0.txt`：合法单字节。
- `GBK-L2.txt`：合法双字节首字节。
- `GBK-T2.txt`：合法双字节尾字节。
- `GBK-H2.txt`：首尾字节分别合法、但组合非法的双字节序列。

生成器还支持 `gb2312`、`big5`、`euc-kr` 和 `shift-jis`。可以用 `--prefix NAME` 覆盖输出文件前缀。

## 比较两个字符映射

```sh
python3 compare_chars.py \
  javascript/GBK-CHARS.txt \
  python/GBK-CHARS.txt
```

输出完整差异：

```sh
python3 compare_chars.py \
  javascript/GBK-CHARS.txt \
  python/GBK-CHARS.txt \
  --verbose
```

退出码：

- `0`：两个映射完全相同。
- `1`：存在映射不一致或只在一侧出现的字节序列。
