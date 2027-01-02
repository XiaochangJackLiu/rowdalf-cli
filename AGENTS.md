# Rowdalf maintainer instructions

Before changing the package version, staging a candidate or updating public downloads, follow the [release checklist](docs/releasing.md). Report the source version, published version, compatibility impact and outstanding qualification separately.

Run `python3.13 -B .github/scripts/check_release.py --base origin/main` and the checks for the current step. Review the README, changelog and packaged `skills/rowdalf/SKILL.md` together. Leave historical evidence and experiment lockfiles intact.

Follow [CONTRIBUTING.md](CONTRIBUTING.md) for branches and reviews. A merge or version change grants no permission to publish. Obtain explicit owner approval for the exact release artifacts before publishing.
