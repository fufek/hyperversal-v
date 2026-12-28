"""Cross-check RFC 8785 serialization against an independent ECMAScript reference."""
import json
import shutil
import subprocess
import unittest
import rfc8785


@unittest.skipUnless(shutil.which("node"), "Node.js is required for independent ECMAScript check")
class IndependentJcsTests(unittest.TestCase):
    def test_numeric_and_unicode_canonicalization_matches_ecmascript(self):
        value = {"numbers":[333333333.33333329, 1e30, 4.5, 2e-3, 1e-27],
                 "unicode":{"€":"Euro", "\r":"CR", "דּ":"Hebrew",
                            "1":"One", "😀":"Emoji", "\u0080":"Control", "ö":"Latin"}}
        payload = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
        js = r"""
const x = JSON.parse(process.argv[1]);
function canonical(v) {
  if (Array.isArray(v)) return "[" + v.map(canonical).join(",") + "]";
  if (v !== null && typeof v === "object") {
    return "{" + Object.keys(v).sort().map(k =>
      JSON.stringify(k) + ":" + canonical(v[k])).join(",") + "}";
  }
  return JSON.stringify(v);
}
process.stdout.write(canonical(x));
"""
        result = subprocess.run(["node", "-e", js, payload], check=True,
                                capture_output=True, text=True)
        self.assertEqual(rfc8785.dumps(value), result.stdout.encode("utf-8"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
