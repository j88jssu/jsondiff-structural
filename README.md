# jsondiff-structural

Structural differ for JSON documents. Two files are parsed and walked in
parallel; every divergence is reported with a JSONPath-like location so it
can be traced back to the source tree without a debugger.

    $ python -m jsondiff a.json b.json
    + $.services[2].owner = "ana"
    ~ $.limits.cpu: 2 -> 4
    - $.meta.legacy = true
    3 change(s): 1 added, 1 removed, 1 changed

Exit status is `0` when the documents agree, `1` when differences were
printed, and `2` when an input could not be read or decoded.

## Install

    git clone https://github.com/j88jssu/jsondiff-structural
    cd jsondiff-structural
    python -m jsondiff --help

The package has no dependencies outside the standard library and targets
Python 3.10 or newer.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--ignore-keys` | empty | Comma separated object keys skipped at every depth |
| `--format` | `text` | `text` prints one line per change, `json` prints a report object |
| `--max-changes` | `0` | Truncate the report after N entries; `0` keeps everything |

Keys listed in `--ignore-keys` are dropped before comparison at any depth,
which is useful for timestamps, revision counters, and other volatile
fields.

## Output format

Text output uses one prefix per change:

| Prefix | Kind | Rendered as |
| --- | --- | --- |
| `+` | added | `+ path = value` |
| `-` | removed | `- path = value` |
| `~` | changed | `~ path: old -> new` |
| `!` | type changed | `! path: old type -> new type` |

The final line is a summary such as `3 change(s): 1 added, 1 removed, 1 changed`.

With `--format json` the report becomes:

    {
      "changes": [{"path": "$.a", "kind": "changed", "old": 1, "new": 2}],
      "summary": {"added": 0, "removed": 0, "changed": 1, "type_changed": 0, "total": 1}
    }

## How it works

The walker pairs objects key by key, arrays index by index, and scalars by
value. Type mismatches are reported before value mismatches so that `true`
and `1` never collapse into a single comparison. Paths start at `$`;
identifier keys use dot notation, everything else is bracketed and quoted.

## Project layout

    jsondiff/core.py     walker, path rendering, loading
    jsondiff/cli.py      argument parsing and report formatting
    tests/               unittest suites for the walker and the CLI

## Development

    python -m unittest discover -s tests -v

The suite covers added, removed, changed, and type-changed results, nested
ignore keys, array index paths, and the three exit codes.

## Limitations

Object key order and array order are significant: reordering a list is
reported as a set of changed indices rather than a move. Truncating with
`--max-changes` also truncates the summary counts.

## License

MIT. See LICENSE.
