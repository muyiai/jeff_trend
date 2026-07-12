# Jeff Trend

每日定时筛选欧易（OKX）全部合约币对的日频震荡候选。

## 当前流程

1. 拉取 OKX `SWAP` 与 `FUTURES` 的 live 合约列表。
2. 对每个合约拉取 `1D` 历史 K 线。
3. 调用震荡条件函数判断是否命中。
4. 将筛选结果输出为 CSV。
5. 可通过内置调度器每日定时运行。

> 震荡条件目前按需求预留为空实现，占位函数会返回 `True`，便于先跑通完整数据流程。后续只需要替换 `default_consolidation_condition` 即可。

## 安装

```bash
python -m pip install -e .
```

## 立即运行一次

```bash
jeff-trend --config config.example.yml run-once
```

## 每日定时运行

编辑 `config.example.yml` 中的 `timezone` 与 `run_time`，然后执行：

```bash
jeff-trend --config config.example.yml schedule
```

输出文件默认位于 `data/screens/okx_daily_contract_screen_YYYYMMDD.csv`。
