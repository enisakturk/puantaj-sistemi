#!/bin/bash
cd /home/pi/puantaj
AY=$(date -d "$(date +%Y-%m-01) -1 month" +%Y-%m)
DOSYA="rapor_aylik_$AY.xlsx"
rm -f "$DOSYA"
printf "1\n$AY\n" | python3 rapor.py
TOKEN="TOKEN_BURAYA"
if [ -f "$DOSYA" ]; then
  curl -s -F chat_id=8682292456 -F document=@"$DOSYA" -F caption="📊 Aylık puantaj raporu: $AY" https://api.telegram.org/bot$TOKEN/sendDocument
else
  curl -s -d chat_id=8682292456 -d text="⚠️ $AY aylık raporu oluşturulamadı" https://api.telegram.org/bot$TOKEN/sendMessage
fi
