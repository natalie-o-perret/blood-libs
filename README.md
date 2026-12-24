# blood-libs

Blood libraries.

Companion to [go-libs](https://github.com/natalie-o-perret/go-libs) and
[roc-libs](https://github.com/natalie-o-perret/roc-libs).

## Packages

No packages have been added yet.
Each library will have its own directory, `package.blood`, README and tests.
Shared libraries live at the top level, and protocol libraries under `protocols/`.
Use Blood's standard library and first-party packages rather than duplicating them.

## Development

Needs [Blood](https://github.com/anomalyco/blood).
To add a package from the repository root:

```sh
blood new data --lib
cd data
blood check
blood test
blood lint
```

Run checks from the package directory.

## Licence

MIT.
