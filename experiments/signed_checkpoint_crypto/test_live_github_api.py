"""Opt-in live GitHub REST smoke test; requires GITHUB_TOKEN and Actions context."""
import json
import os
import re
import urllib.request
import unittest


@unittest.skipUnless(os.environ.get("GRIMORIA_LIVE_GITHUB_API") == "1",
                     "live GitHub API test is enabled only in the dedicated Actions step")
class LiveGitHubApiSmoke(unittest.TestCase):
    def get_json(self, url):
        headers = {"Accept":"application/vnd.github+json",
                   "X-GitHub-Api-Version":"2022-11-28",
                   "User-Agent":"grimoria-live-api-smoke"}
        token = os.environ.get("GH_TOKEN")
        if token:
            headers["Authorization"] = "Bearer " + token
        request = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(request, timeout=30) as response:
            self.assertEqual(response.status, 200)
            raw = response.read(20_000_001)
        self.assertLessEqual(len(raw), 20_000_000)
        return json.loads(raw.decode("utf-8"))

    def test_commit_and_recursive_tree_are_retrievable_at_exact_sha(self):
        repository = os.environ["GITHUB_REPOSITORY"]
        commit_sha = os.environ["GITHUB_SHA"]
        self.assertRegex(commit_sha, r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
        base = "https://api.github.com/repos/" + repository + "/git"
        commit = self.get_json(base + "/commits/" + commit_sha)
        tree_sha = commit.get("tree", {}).get("sha")
        self.assertIsInstance(tree_sha, str)
        self.assertRegex(tree_sha, r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$")
        tree = self.get_json(base + "/trees/" + tree_sha + "?recursive=1")
        self.assertIs(tree.get("truncated"), False)
        paths = {entry.get("path") for entry in tree.get("tree", [])}
        self.assertIn("experiments/signed_checkpoint_crypto/verified_remote_history.py", paths)


if __name__ == "__main__":
    unittest.main(verbosity=2)
