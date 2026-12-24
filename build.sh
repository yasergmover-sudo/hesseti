#!/bin/bash
set -euo pipefail
export JAVA_HOME=$HOME/jdk
export PATH=$JAVA_HOME/bin:$PATH
SDK=$HOME/sdk
BT=$SDK/build-tools/35.0.0
PLAT=$SDK/platforms/android-35/android.jar
P=/workspace/hesseti
OUT=/tmp/hbuild
rm -rf $OUT
mkdir -p $OUT/res $OUT/classes $OUT/gen $OUT/dex

echo "== aapt2 compile =="
$BT/aapt2 compile --dir $P/res -o $OUT/res.zip

echo "== aapt2 link =="
$BT/aapt2 link -o $OUT/base.apk \
  -I $PLAT \
  --manifest $P/AndroidManifest.xml \
  --java $OUT/gen \
  --min-sdk-version 24 \
  --target-sdk-version 35 \
  --version-code 1 \
  --version-name 1.0.0 \
  --auto-add-overlay \
  $OUT/res.zip

echo "== javac =="
find $P/java $OUT/gen -name '*.java' > $OUT/sources.txt
javac -encoding UTF-8 -source 8 -target 8 -nowarn -bootclasspath $PLAT -classpath $PLAT -d $OUT/classes @$OUT/sources.txt

echo "== d8 =="
$BT/d8 --lib $PLAT --min-api 24 --output $OUT/dex $(find $OUT/classes -name '*.class')

echo "== add dex =="
cp $OUT/base.apk $OUT/unsigned.apk
(cd $OUT/dex && zip -q -X $OUT/unsigned.apk classes.dex)

echo "== zip contents =="
unzip -v $OUT/unsigned.apk > $OUT/zip.txt; sed -n "1,6p" $OUT/zip.txt; grep -E "arsc|classes.dex" $OUT/zip.txt

echo "== zipalign =="
$BT/zipalign -f -p 4 $OUT/unsigned.apk $OUT/aligned.apk
$BT/zipalign -c -p -v 4 $OUT/aligned.apk > $OUT/align.txt; tail -3 $OUT/align.txt

echo "== sign =="
PASS=$(grep '^storePassword=' keys/keystore.properties | cut -d= -f2)
mkdir -p /downloads
$BT/apksigner sign --ks keys/hesseti-release.jks --ks-pass "pass:$PASS" --key-pass "pass:$PASS" \
  --ks-key-alias hesseti --v1-signing-enabled true --v2-signing-enabled true --v3-signing-enabled true --v4-signing-enabled false \
  --min-sdk-version 24 --out /downloads/Hesseti-1.0.0.apk $OUT/aligned.apk

echo "== verify =="
$BT/apksigner verify --verbose --print-certs /downloads/Hesseti-1.0.0.apk
echo "== align check signed =="
$BT/zipalign -c -p -v 4 /downloads/Hesseti-1.0.0.apk > $OUT/align2.txt; tail -3 $OUT/align2.txt
echo "== badging =="
$BT/aapt2 dump badging /downloads/Hesseti-1.0.0.apk | head -12
ls -l /downloads/Hesseti-1.0.0.apk
