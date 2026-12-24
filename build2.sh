#!/bin/bash
set -euo pipefail
PROJ=$1; OUTNAME=$2; VC=$3; VN=$4
export JAVA_HOME=$HOME/jdk
export PATH=$JAVA_HOME/bin:$PATH
BT=$HOME/sdk/build-tools/35.0.0
PLAT=$HOME/sdk/platforms/android-35/android.jar
CORE=/workspace/hesseti/core/java
OUT=/tmp/hb-$VC-$OUTNAME
rm -rf $OUT
mkdir -p $OUT/res $OUT/classes $OUT/gen $OUT/dex

echo "== aapt2 compile ($PROJ) =="
$BT/aapt2 compile --dir $PROJ/res -o $OUT/res.zip

echo "== aapt2 link =="
$BT/aapt2 link -o $OUT/base.apk -I $PLAT --manifest $PROJ/AndroidManifest.xml \
  --java $OUT/gen -A $PROJ/assets \
  --min-sdk-version 24 --target-sdk-version 35 \
  --version-code $VC --version-name $VN --auto-add-overlay $OUT/res.zip

echo "== javac =="
find $PROJ/java $CORE $OUT/gen -name '*.java' > $OUT/sources.txt
javac -encoding UTF-8 -source 8 -target 8 -nowarn -g:none -bootclasspath $PLAT -classpath $PLAT -d $OUT/classes @$OUT/sources.txt

echo "== d8 =="
$BT/d8 --release --lib $PLAT --min-api 24 --output $OUT/dex $(find $OUT/classes -name '*.class')

echo "== pack =="
cp $OUT/base.apk $OUT/unsigned.apk
(cd $OUT/dex && zip -q -X $OUT/unsigned.apk classes.dex)
$BT/zipalign -f -p 4 $OUT/unsigned.apk $OUT/aligned.apk

echo "== sign =="
PASS=$(grep '^storePassword=' /workspace/hessi/keys/keystore.properties 2>/dev/null | cut -d= -f2 || true)
PASS=$(grep '^storePassword=' /workspace/hesseti/keys/keystore.properties | cut -d= -f2)
mkdir -p /downloads
$BT/apksigner sign --ks /workspace/hesseti/keys/hesseti-release.jks --ks-pass "pass:$PASS" --key-pass "pass:$PASS" \
  --ks-key-alias hesseti --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true \
  --v4-signing-enabled false --min-sdk-version 24 --out /downloads/$OUTNAME $OUT/aligned.apk

echo "== verify =="
$BT/apksigner verify --verbose --min-sdk-version 23 /downloads/$OUTNAME | head -5
$BT/zipalign -c -p -v 4 /downloads/$OUTNAME > $OUT/align.txt
grep "resources.arsc" $OUT/align.txt
tail -1 $OUT/align.txt
$BT/aapt2 dump badging /downloads/$OUTNAME | grep -E "^package|minSdkVersion|targetSdkVersion|application-label:"
ls -l /downloads/$OUTNAME
sha256sum /downloads/$OUTNAME
