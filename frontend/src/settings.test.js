import { describe, expect, it } from "vitest";
import { flattenStyleRows, updateParagraph } from "./settings.js";

describe("flattenStyleRows", () => {
  it("returns editable rows in document style order", () => {
    const settings = {
      styles: {
        body: { label: "正文", font: "仿宋GB2312", size_pt: 16 },
        title: { label: "标题", font: "方正小标宋简体", size_pt: 22 },
        heading1: { label: "一级标题", font: "黑体", size_pt: 16 },
      },
    };

    expect(flattenStyleRows(settings).map((row) => row.key)).toEqual(["title", "body", "heading1"]);
  });
});

describe("updateParagraph", () => {
  it("updates numeric paragraph settings", () => {
    const settings = { paragraph: { first_line_indent_chars: 2 } };

    expect(updateParagraph(settings, "first_line_indent_chars", "3")).toEqual({
      paragraph: { first_line_indent_chars: 3 },
    });
  });
});
