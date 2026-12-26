#!/bin/bash
set -xe

[ -d build ] || git clone https://gitlab.com/ubports/porting/community-ports/halium-generic-adaptation-build-tools.git build

# File modes are copied into the image as they are. NetworkManager ignores dispatcher
# scripts that are writable by group or others, which a checkout made with umask 0002 has.
chmod -R go-w overlay

exec ./build/build.sh "$@"
