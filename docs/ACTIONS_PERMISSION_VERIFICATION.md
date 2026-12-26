# GitHub Actions pull-request permission verification

This file provides a harmless push trigger to verify that the repository allows the autonomous evolution workflow to publish its run artifacts and open a pull request.

The verification is complete only when a post-change workflow run succeeds and its logs confirm that the publish step created a pull request. A successful CI run alone is not sufficient.
