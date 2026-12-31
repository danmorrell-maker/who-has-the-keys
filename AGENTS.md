# Local tests

There is one test file and it runs in seconds, so every change runs the whole suite, before a release too.
If the tests are ever split: run the files that import or name what you changed, and everything on any doubt.
A change in behavior needs a test that fails without it.

```sh
for tz in UTC America/Chicago; do TZ=$tz python3 -m unittest discover -s tests || { echo "FAIL $tz"; exit 1; }; done
```
