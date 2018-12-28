#!/bin/bash
set -euo pipefail

for i in *_in.hcl; do
    cat $i | terraform fmt - > $(basename -s _in.hcl $i)_out.hcl
done

