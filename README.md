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
| 1 | モデルを Drive に保存 | スクリプト実装済み / Colab 未実行 |
| 2 | Colab で OpenAI 互換サーバ | 実装済み / Colab 未実行 |
| 3 | トンネル + ローカルから API | 実装済み・**モックで全テスト PASS** / 実機未実行 |
| 4 | Pi と接続 | **本物の Pi 1.7.0 でモック相手にツール実行（streaming tool_calls → ローカル read → 回答）まで確認** / Colab 実機未実行 |
| 5 | エージェント能力検証 | シナリオ A1〜A11・ランナー実装済み・**本物の Pi + モックでランナー動作確認（A1 PASS、複数ターン・並列ツール経路も確認）** / 実 LLM 未実行 |
| 6 | ドキュメント | MANUAL / TROUBLESHOOTING / 記事構成 作成済み（結果は実機後に追記） |

## 結果サマリ

（実機検証後に `tests/results/*/summary.md` から転記）
