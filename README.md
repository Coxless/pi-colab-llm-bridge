# pi-colab-llm-bridge

ローカル PC の **Pi コーディングエージェント**（[`@earendil-works/pi-coding-agent`](https://www.npmjs.com/package/@earendil-works/pi-coding-agent)）の推論バックエンドを、**Google Colab GPU 上の Open LLM**（llama.cpp `llama-server` + Qwen3-8B GGUF）にして、ツール実行（read / write / edit / bash）や複数ステップのタスクができるかを検証するプロジェクト。

```
ローカル: Pi (ツールはローカル実行) ──HTTPS──► cloudflared ──► llama-server :8000 (Colab T4) ──► Google Drive 上の GGUF
```

## 最短手順

Colab 側は**ノートブックを手動で実行**する（Colab MCP 経由の自動実行は検討したが不採用。理由は [journal 05](docs/journal/2026-11-28-05-decision-manual-colab.md)）。

1. **Colab**: `colab/pi_colab_llm_server.ipynb` を開き、T4 GPU で上から実行 → 最後に出る `COLAB_BASE_URL` / `COLAB_API_KEY` を控える
2. **ローカル**:
   ```bash
   bash pi/setup.sh --install-node --install-pi                      # 初回のみ（Node 22 + Pi 1.7.0）
   cp pi/.env.example pi/.env && $EDITOR pi/.env                     # 2 行を貼り付け
   bash pi/setup.sh                                                  # 設定生成 + 疎通確認
   python3 tests/api/run_all.py                                      # API 直叩きテスト
   bash pi/pi.sh                                                     # Pi を起動
   bash tests/agent/run_scenarios.sh                                 # エージェント能力テスト A1〜A11
   ```

詳しくは **[docs/MANUAL.md](docs/MANUAL.md)**。

## ドキュメント

| | |
|---|---|
| [PLAN.md](PLAN.md) | 計画 |
| [docs/MANUAL.md](docs/MANUAL.md) | 動作確認の手順書 |
| [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) | ハマりどころ |
| [docs/COLAB_MCP.md](docs/COLAB_MCP.md) | （参考・不採用）Colab MCP エンドポイントで Colab 側を自動実行する案 |
| [docs/journal/](docs/journal/) | 試行錯誤ログ |
| [docs/article/outline.md](docs/article/outline.md) | 記事の構成案 |

## 構成

```
colab/   ノートブック + scripts (00 mount → 10 download → 20 llama.cpp → 30 server → 40 tunnel → 50 healthcheck) + config/models.yaml
pi/      setup.sh, pi.sh(ラッパー), models.json.template, .env.example, extensions/get_weather.ts
tests/   api/(直叩き) agent/(シナリオ・フィクスチャ・ランナー) mock/(ハーネス検証用) results/(実行結果)
docs/    MANUAL, TROUBLESHOOTING, journal, article
```

## 進捗

| Phase | 内容 | 状態 |
|---|---|---|
| 0 | 下準備・Pi 仕様調査 | **完了**（Node v22.23.5 / Pi 1.7.0 を導入・確認） |
| 1 | モデルを Drive に保存 | **Colab 実機で実行** |
| 2 | Colab で OpenAI 互換サーバ | **T4 で稼働**（1 回目は CPU ランタイムで失敗 → 20_setup に GPU 確認を追加） |
| 3 | トンネル + ローカルから API | **実機 19/19 PASS** |
| 4 | Pi と接続 | **実機で会話・ツール実行 OK** |
| 5 | エージェント能力検証 | 8B OFF: 8/11、8B ON: 5/11、14B: 8/11。**どの構成でも A4・A6 が未達** |
| 6 | ドキュメント | MANUAL / TROUBLESHOOTING / 記事構成 作成済み（結果は実機後に追記） |

## 結果サマリ

2026-11-28 / Colab T4 / Qwen3-8B Q4_K_M / llama.cpp b12823 / Pi 1.7.0（詳細: [journal 06](docs/journal/2026-11-28-06-colab-t4-first-run.md)）

**API**（`tests/results/20261128_210356_api_qwen3-8b/`）: 19/19 PASS。TTFT 中央値 0.24s、**33.5 tokens/s**（トンネル経由）

**エージェント A1〜A11 × 3**（`tests/results/20261128_210429_agent_qwen3-8b/`）

| # | 能力 | 成功 | 判定 | 失敗の原因 |
|---|---|---|---|---|
| A1 | read | 3/3 | OK | |
| A2 | write | 3/3 | OK | |
| A3 | edit | 3/3 | OK | |
| A4 | bash | 1/3 | **NG** | `find \| xargs wc -l \| awk` で wc の `total` 行まで足して 134（2 倍）と回答 |
| A5 | 複数ステップ | 3/3 | OK | |
| A6 | エラー回復 | 0/3 | **NG** | read が失敗すると探索せず「見つかりません」で終了 |
| A7 | 複数ターン | 3/3 | OK | |
| A8 | 長いコンテキスト | 3/3 | OK | |
| A9 | 複数ファイル | 3/3 | OK | |
| A10 | カスタムツール | 3/3 | OK | |
| A11 | 実タスク | 0/3 | **NG** | write の引数 JSON 内で `"` をエスケープし損ね、llama.cpp が引数を途中で打ち切る → SyntaxError。テストも実行せず終了 |

PLAN の完了条件（A1〜A9 が 2/3 以上）には **A4・A6 が未達**。

**Qwen3-14B**（thinking OFF）: 8/11 OK、A4 0/3・A6 1/3 で依然未達、10.2 tokens/s → [journal 08](docs/journal/2026-11-28-08-qwen3-14b.md)。

thinking ON（`--label think`）では **5/11 に悪化**（ツール結果の後に思考だけで終わり本文が空、など）→ [journal 07](docs/journal/2026-11-28-07-thinking-on.md)。
