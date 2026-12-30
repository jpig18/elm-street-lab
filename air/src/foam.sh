#!/bin/sh
# Run a command inside the OpenFOAM image, as you, with limits. Usage: src/foam.sh <folder inside this project> "<command>"
here=$(cd "$(dirname "$0")/.." && pwd); mkdir -p "$here/build/bin"
exec docker run --rm --entrypoint bash -u "$(id -u):$(id -g)" --cpus="${CPUS:-8}" --memory="${MEM:-5g}" --shm-size=1g -v "$here":/work opencfd/openfoam-default:2512 -c "
export HOME=/work/build; source /usr/lib/openfoam/openfoam2512/etc/bashrc >/dev/null 2>&1; export FOAM_USER_APPBIN=/work/build/bin PATH=/work/build/bin:\$PATH; cd '/work/$1'; $2"
