#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
workdir=$(mktemp -d)
trap 'rm -rf "$workdir"' EXIT
swiftc -parse-as-library tests/WebKitWorkflow.swift -o "$workdir/check"
"$workdir/check"

