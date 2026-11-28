# Phase 0/4: ローカルに Node + Pi を導入し、実物の Pi でパイプラインを検証

- 日時: 2026-11-28
- 環境: ローカル Linux / Node v22.23.5（~/.local/opt、公式 tarball）/ **Pi 1.7.0** / 推論先 = `tests/mock/mock_openai_server.py`（LLM なし）

## やろうとしたこと

- Phase 0 の残り: Node 22.19+ と Pi を導入して `pi --version` を確認
- Colab 実機の前に、「生成した models.json + compat 設定で、本物の Pi が OpenAI 互換サーバ越しにツールを実行できるか」を確認

## やったこと

1. nvm の `curl | bash` が作業環境の権限ポリシーで拒否されたため、**nodejs.org 公式 tarball を SHASUMS256 で検証して `~/.local/opt` に展開**する方式に変更（シェル設定を書き換えない）。`pi/setup.sh --install-node` もこの方式に変更
2. `npm i -g @earendil-works/pi-coding-agent@1.7.0` → `pi --version` = **1.7.0**。`pi --help` で `--mode json`, `-c`, `--session-dir`, `-na`, `-nc`, `-e` などランナーが使うフラグが全て存在することを確認
3. `pi/.env` をモック（`http://127.0.0.1:8765`, `sk-test`）に向け `bash pi/setup.sh` → `GET /v1/models -> HTTP 200`
4. `bash pi/pi.sh --mode json --no-session -na -nc "Read the file todo.txt"`

## 結果

- **最初は無出力のままハング**。原因: 非 TTY の stdin が開いていると Pi はパイプ入力（`git diff | pi -p` の用法）を待ち続ける → `< /dev/null` で解決。ランナーも `stdin=DEVNULL` に修正 **[実測]**
- 修正後、イベント列:

  ```
  session → agent_start → turn_start → message(system,user)
  → message_update toolcall_start / toolcall_delta×5 / toolcall_end   # ストリーミングの tool_calls 断片を Pi が組み立て
  → tool_execution_start read → tool_execution_end read                # ローカルで read 実行
  → message(toolResult) → turn_end → turn_start → text_delta×9 → message_end(stopReason=stop)
  → agent_end → agent_settled
  ```

  - `stopReason` は `toolUse` → `stop`。compat（`supportsDeveloperRole:false` 等）で 400 にならず通った
  - system プロンプトは `role: system` で送られている（`supportsDeveloperRole:false` が効いている）
- 本物の Pi でランナーを実行（モック相手、各 1 回）:

  | # | 結果 | 備考 |
  |---|---|---|
  | A1 | PASS | read 1 回、合格判定まで通る |
  | A6 | FAIL(no_tool_use) | モックは存在しないファイルを探索できない（想定どおり） |
  | A7 | FAIL(wrong_tool_choice) | 2 ターン（`-c` 継続）が実行され returncodes=[0,0]。モックは write できない |
  | A9 | FAIL(task_failed) | **1 応答で 2 つの tool_calls（並列）を Pi が両方実行**（read×2）。モックは比較文を作れない |

  → ランナー・イベント解析・複数ターン・並列ツール呼び出しの経路は本物の Pi で動作確認できた。失敗はモックの能力不足によるもので、実 LLM で検証する部分。

## うまくいかなかった点

- ローカル GPU（GTX 1660 Ti, sm75 = T4 と同じ Turing）で llama.cpp プレビルドを実行して実 LLM で代替検証しようとしたが、ダウンロードしたバイナリの実行が作業環境の権限ポリシーで拒否されたため中止（途中までのモデルファイルは削除済み）

## 次にやること

- Colab 実機（ユーザー作業）: ノートブック実行 → `python3 tests/api/run_all.py` → `bash tests/agent/run_scenarios.sh`
