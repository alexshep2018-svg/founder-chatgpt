import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from van_westendorp import read


class PricingLocaleTests(unittest.TestCase):
    def test_equivalent_en_and_ru_number_formats(self):
        with tempfile.TemporaryDirectory() as directory:
            english = Path(directory) / "en.csv"
            russian = Path(directory) / "ru.csv"
            english.write_text(
                "too_cheap,cheap,expensive,too_expensive\n"
                '"$1,200.50",$1300,$1500,$1600\n',
                encoding="utf-8",
            )
            russian.write_text(
                "too_cheap;cheap;expensive;too_expensive\n"
                "1 200,50 ₽;1300 ₽;1500 ₽;1600 ₽\n",
                encoding="utf-8-sig",
            )
            expected = ([(1200.5, 1300, 1500, 1600)], 0)
            self.assertEqual(read(english, currency="USD"), expected)
            self.assertEqual(read(russian, ",", ";", currency="RUB"), expected)

    def test_conflicting_currency_symbol_is_excluded(self):
        with tempfile.TemporaryDirectory() as directory:
            survey = Path(directory) / "survey.csv"
            survey.write_text(
                "too_cheap;cheap;expensive;too_expensive\n"
                "$10;20 ₽;30 ₽;40 ₽\n"
                "10;20;30;40\n",
                encoding="utf-8",
            )
            self.assertEqual(read(survey, ",", ";", currency="RUB"), ([(10, 20, 30, 40)], 1))
