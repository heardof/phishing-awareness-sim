"""Regression tests for batch email layout diversity analysis."""

from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from check_email_diversity import (  # noqa: E402
    extract_signature,
    find_similar_pairs,
    similarity_score,
)


LETTER_AND_TABLE = """<!DOCTYPE html><html><head><meta charset="UTF-8"></head><body>
<table role="presentation"><tr><td>
<p>各位同事：</p>
<p>为配合近期业务调整，现将具体安排说明如下。</p>
<h3>调整内容</h3>
<table role="presentation"><tr><th>项目</th><th>内容</th></tr>
<tr><td>邮件归档</td><td>按既定规则执行</td></tr>
<tr><td>附件查看</td><td>采用在线预览</td></tr></table>
<p>详情请查看 <a href="link">说明</a></p>
<p>IT 服务台</p>
</td></tr></table></body></html>"""


PROCESS_AND_FAQ = """<!DOCTYPE html><html><head><meta charset="UTF-8"></head><body>
<table role="presentation"><tr><td>
<p>各位同事：</p>
<blockquote>本次事项涉及后续流程安排，请阅读以下步骤。</blockquote>
<ol><li>核对当前资料</li><li>完成必要准备</li><li>通过指定渠道提交</li></ol>
<hr>
<h3>常见问题</h3>
<dl><dt>是否需要重新申请？</dt><dd>按现有流程处理。</dd>
<dt>如何查询进度？</dt><dd>通过服务门户查询。</dd></dl>
<p><a href="link">查看流程说明</a></p>
<p>服务支持团队</p>
</td></tr></table></body></html>"""


class EmailDiversityTests(unittest.TestCase):
    def test_text_changes_do_not_make_same_template_unique(self) -> None:
        first = extract_signature(LETTER_AND_TABLE)
        changed_copy = LETTER_AND_TABLE.replace("各位同事", "您好").replace(
            "#", "#"
        )
        second = extract_signature(changed_copy)
        self.assertEqual(similarity_score(first, second), 1.0)
        matches = find_similar_pairs({"first": first, "copy": second})
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0].score, 1.0)

    def test_distinct_layout_families_have_lower_similarity(self) -> None:
        letter = extract_signature(LETTER_AND_TABLE)
        process = extract_signature(PROCESS_AND_FAQ)
        self.assertLess(similarity_score(letter, process), 0.88)
        self.assertEqual(find_similar_pairs({"letter": letter, "process": process}), [])

    def test_component_counts_capture_lists_faq_and_tables(self) -> None:
        signature = extract_signature(PROCESS_AND_FAQ)
        counts = dict(signature.component_counts)
        self.assertGreaterEqual(counts.get("ol", 0), 1)
        self.assertGreaterEqual(counts.get("li", 0), 3)
        self.assertGreaterEqual(counts.get("blockquote", 0), 1)
        self.assertGreaterEqual(counts.get("dl", 0), 1)

    def test_inline_color_changes_do_not_create_false_diversity(self) -> None:
        styled_a = LETTER_AND_TABLE.replace(
            "<h3>调整内容</h3>",
            '<h3 style="color:#333333;font-size:15px;">调整内容</h3>',
        )
        styled_b = styled_a.replace("#333333", "#245A88")
        self.assertEqual(
            similarity_score(extract_signature(styled_a), extract_signature(styled_b)),
            1.0,
        )

    def test_table_geometry_is_part_of_signature(self) -> None:
        two_column = extract_signature(LETTER_AND_TABLE)
        three_column_html = LETTER_AND_TABLE.replace(
            "<th>项目</th><th>内容</th>",
            "<th>项目</th><th>内容</th><th>影响</th>",
        ).replace(
            "<tr><td>邮件归档</td><td>按既定规则执行</td></tr>",
            "<tr><td>邮件归档</td><td>按既定规则执行</td><td>相关用户</td></tr>",
        )
        three_column = extract_signature(three_column_html)
        self.assertNotEqual(two_column.table_shapes, three_column.table_shapes)

    def test_single_email_batch_is_not_flagged(self) -> None:
        signature = extract_signature(LETTER_AND_TABLE)
        self.assertEqual(find_similar_pairs({"only-one": signature}), [])


if __name__ == "__main__":
    unittest.main()
