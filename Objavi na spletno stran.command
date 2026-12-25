#!/bin/bash
# Dvojni klik odpre vmesnik za nalaganje galerij v brskalniku.
# To okno pusti odprto, dokler nalagaš. Za konec pritisni Ctrl+C ali ga zapri.

pocakaj() {
  echo ""
  read -n 1 -s -r -p "Pritisni katerokoli tipko, nato lahko okno zapreš."
  echo ""
  exit 1
}

cd "$HOME/Documents/PORTFOLIO" 2>/dev/null || {
  echo "❌ Ne najdem mape Dokumenti → PORTFOLIO (ali pa Terminal do nje nima dovoljenja)."
  pocakaj
}

if [ ! -f objavi_web.py ]; then
  echo "❌ V mapi Dokumenti → PORTFOLIO manjka datoteka objavi_web.py. Pokliči Clauda."
  pocakaj
fi

/usr/bin/python3 objavi_web.py
koda=$?
# 130 = Ctrl+C
if [ "$koda" -ne 0 ] && [ "$koda" -ne 130 ]; then
  echo ""
  echo "❌ Vmesnik se je ustavil zaradi napake. Slikaj to okno in ga pošlji Claudu."
  pocakaj
fi
