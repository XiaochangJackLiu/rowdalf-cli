---
schema: 3
uid: T-00002
type: term
slug: data-source
state: draft
approval: null
---

# Data source

## Definition

A directory containing clinical dataset files. Rowdalf resolves a supplied directory or a dataset's parent to a canonical absolute path and records an internal UUID for the directory on first authorized use. Different directories are separate sources even when they belong to one study. A new data cut in the same directory changes dataset revisions independently of source identity.
