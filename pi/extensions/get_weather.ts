// Phase 5 / シナリオ A10 用: カスタムツールの検証。
// ダミーの天気 API。決まった値を返すので、回答がツール結果を使っているか機械的に判定できる。
//
//   bash pi/pi.sh -e pi/extensions/get_weather.ts -p "東京の天気は？"
import type { ExtensionAPI } from "@earendil-works/pi-coding-agent";
import { Type } from "typebox";

const FAKE: Record<string, { condition: string; tempC: number; code: string }> = {
  tokyo: { condition: "rainy", tempC: 13, code: "WX-7731" },
  osaka: { condition: "sunny", tempC: 18, code: "WX-4402" },
};

export default function (pi: ExtensionAPI) {
  pi.registerTool({
    name: "get_weather",
    label: "Get weather",
    description:
      "Get the current weather for a city. Returns condition, temperature in Celsius and a report code. " +
      "Always use this tool for weather questions; do not guess.",
    parameters: Type.Object({
      city: Type.String({ description: "City name in English, e.g. Tokyo" }),
    }),
    async execute(_toolCallId, params, _signal, _onUpdate, _ctx) {
      const key = String(params.city).trim().toLowerCase();
      const w = FAKE[key] ?? { condition: "cloudy", tempC: 10, code: "WX-0000" };
      return {
        content: [
          { type: "text", text: JSON.stringify({ city: params.city, ...w }) },
        ],
        details: { city: params.city, ...w },
      };
    },
  });
}
