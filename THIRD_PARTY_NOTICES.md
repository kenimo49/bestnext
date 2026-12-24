# 使っている OSS

bestnext が動くときに使う OSS (`pyproject.toml` の `dependencies`)。

| 名前 | bestnext が求める版 | ライセンス | URL |
|---|---|---|---|
| mcp (MCP の Python SDK) | `>=1.2,<2` | MIT | https://github.com/modelcontextprotocol/python-sdk |
| PyYAML | `>=5.1` | MIT | https://github.com/yaml/pyyaml |

テストだけで使うもの (`pip install -e '.[test]'` のときだけ入る):

| 名前 | ライセンス | URL |
|---|---|---|
| pytest | MIT | https://github.com/pytest-dev/pytest |

bestnext の repo と配るパッケージには、これらのコードを入れていない。入れるときに PyPI から入る。
mcp は入れるときに自分の依存 (pydantic・httpx・starlette・uvicorn・anyio など) も入れる。どれが入るかは mcp の版で変わるので、それぞれのライセンスは入れた環境で `pip show <名前>` か、各パッケージの LICENSE で見る。
