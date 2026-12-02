import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from orivest.isin import place_principale, format_valide
from orivest.marches import choisir_indice
q = lambda s, ex, t="EQUITY", d=None: {"symbol": s, "exchange": ex, "quoteType": t, "exchDisp": d or ex, "longname": s}
# Airbus : ISIN néerlandais, cotée à Paris (et en Allemagne, hors cote aux États-Unis)
c, r = place_principale("NL0000235190", [q("EADSY", "PNK"), q("AIR.DE", "GER"), q("AIR.PA", "PAR")])
assert c and c["symbole"] == "AIR.PA" and c["pays"] == "FR", (c, r)
# Apple : places multiples, on garde le Nasdaq
c, r = place_principale("US0378331005", [q("APC.DE", "GER"), q("AAPL", "NMS"), q("AAPL.MX", "MEX")])
assert c["symbole"] == "AAPL" and c["pays"] == "US"
# ETF refusé, marché émergent refusé, hors cote seul refusé
assert place_principale("FR0007052782", [q("C40.PA", "PAR", "ETF")])[1].startswith("Cet ISIN correspond à un ETF")
assert "Chine" in place_principale("CNE100000296", [q("601398.SS", "SHH")])[1]
assert "hors cote" in place_principale("US0000000000", [q("XXXX", "PNK")])[1]
for i in ["FR0000120271", "US0378331005", "NL0000235190", "GB0002374006", "DE0007164600", "JP3633400001"]:
    assert format_valide(i), i
print(choisir_indice(["FR", "FR"])[0], choisir_indice(["US"])[0], choisir_indice(["FR", "US"])[0], choisir_indice(["JP"])[0])
print("ISIN OK")
