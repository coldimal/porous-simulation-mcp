#!/usr/bin/env bash
# WSL Ubuntu, C++14 and GCC 15. Run with the porous-mcp environment activated.
set -euo pipefail
D="${POROUS_DEPS:-$HOME/.local/share/porous-mcp}"
mkdir -p "$D"
if [[ -x "$D/mofid/bin/sbu" && -f "$D/lib/mofid/paths.py" ]]; then
    echo 'MOFid already built. Run the reference tests to verify it.'
    exit 0
fi
if [[ -e "$D/mofid" || -e "$D/lib/mofid" ]]; then
    echo 'Existing partial build. Set POROUS_DEPS to a new directory.' >&2
    exit 1
fi
if [[ ! -x "$D/cmake3/cmake/data/bin/cmake" ]]; then
    python -m pip install -t "$D/cmake3" cmake==3.31.6
fi
export PATH="$D/cmake3/cmake/data/bin:$PATH"
git clone --branch v1.1.0 --depth=1 https://github.com/snurr-group/mofid.git "$D/mofid"
cd "$D/mofid"
test "$(git rev-parse HEAD)" = f94d0f96a1a3ff2e7b278b58c76d5a39b3e43806
export CXXFLAGS='-std=gnu++14 -include cstdint -include algorithm -include ctime -include limits'
sed -i '1i#include <ctime>' openbabel/include/openbabel/obutil.h
f=openbabel/external/rapidjson-1.1.0/include/rapidjson/document.h
sed -i '319s/GenericStringRef& operator=.*$/GenericStringRef\& operator=(const GenericStringRef\&) = delete;/' "$f"
cmake -S openbabel -B openbabel/build -DCMAKE_CXX_FLAGS="-std=gnu++14 -include cstdint -include algorithm" \
    -DCMAKE_INSTALL_PREFIX="$PWD/openbabel/installed" -DBUILD_GUI=OFF \
    -DEIGEN3_INCLUDE_DIR="$PWD/eigen" -DBUILD_TESTING=OFF
cmake --build openbabel/build --parallel 6
cmake --install openbabel/build
cmake -S src -B bin -DOpenBabel2_DIR="$PWD/openbabel/build"
cmake --build bin --parallel 5
python set_paths.py
mkdir -p "$D/lib"
ln -s "$PWD/Python" "$D/lib/mofid"
