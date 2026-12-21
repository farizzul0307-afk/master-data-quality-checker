import os
import unittest

import mdq

HERE = os.path.dirname(os.path.abspath(__file__))


def row(**kw):
    base = dict(material_id="MAT-00001", description="Hex nut M8", material_type="RAW",
                base_uom="EA", plant="P100", weight_kg="0.1", unit_price="1.5", stock="10")
    base.update(kw)
    return base


def rules(rows):
    return sorted(i[3] for i in mdq.check_rows(rows))


class SingleRowRules(unittest.TestCase):
    def test_clean_row_has_no_issues(self):
        self.assertEqual(rules([row()]), [])

    def test_missing_field(self):
        self.assertEqual(rules([row(plant="")]), ["missing-field"])

    def test_bad_id_format(self):
        self.assertEqual(rules([row(material_id="MAT-12")]), ["id-format"])

    def test_description_over_40_characters(self):
        self.assertEqual(rules([row(description="x" * 41)]), ["description-length"])
        self.assertEqual(rules([row(description="x" * 40)]), [])

    def test_uom_with_suggestion(self):
        issue = mdq.check_rows([row(base_uom="pcs")])[0]
        self.assertEqual(issue[3], "uom")
        self.assertIn("did you mean PC", issue[4])

    def test_negative_and_not_a_number(self):
        self.assertEqual(rules([row(stock="-1")]), ["negative"])
        self.assertEqual(rules([row(weight_kg="abc")]), ["not-a-number"])

    def test_zero_price_is_a_warning(self):
        issue = mdq.check_rows([row(unit_price="0")])[0]
        self.assertEqual((issue[0], issue[3]), (mdq.WARNING, "zero-price"))


class AcrossRows(unittest.TestCase):
    def test_duplicate_id_flags_both_rows(self):
        found = [i for i in mdq.check_rows([row(), row(description="Other thing")]) if i[3] == "duplicate-id"]
        self.assertEqual([i[1] for i in found], [1, 2])

    def test_similar_description_ignores_case_and_word_order(self):
        rows = [row(material_id="MAT-00001", description="Hex bolt M8x40"),
                row(material_id="MAT-00002", description="m8x40 HEX BOLT")]
        self.assertEqual(rules(rows), ["similar-description", "similar-description"])

    def test_same_description_different_type_is_not_flagged(self):
        rows = [row(material_id="MAT-00001", material_type="RAW"),
                row(material_id="MAT-00002", material_type="PACK")]
        self.assertEqual(rules(rows), [])


class SampleFile(unittest.TestCase):
    def test_sample_file_finds_exactly_the_planted_problems(self):
        issues = mdq.check_rows(mdq.read_csv(os.path.join(HERE, "sample_materials.csv")))
        counts = {k: v for k, v in mdq.summary(issues).items()}
        self.assertEqual(sum(1 for i in issues if i[0] == mdq.ERROR), 10)
        self.assertEqual(sum(1 for i in issues if i[0] == mdq.WARNING), 4)
        self.assertEqual(counts[(mdq.ERROR, "duplicate-id")], 2)
        self.assertEqual(counts[(mdq.ERROR, "uom")], 2)


if __name__ == "__main__":
    unittest.main()
