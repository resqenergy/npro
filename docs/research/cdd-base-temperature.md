# Base temperature for cooling degree days (CDD) in npro

Research for GitHub issue #2. Researched 2026-11-30.

## Question

`npro/cooling.py::calculate_cdd(..., case="cooling")` averages hourly air temperature to daily means. A day counts if its mean is above `limit_temp` (`limitTempCool` = 18 °C), and it adds `max(0, T_mean - base_temp)`. The cooling factor is `CDD(weather year) / CDD(reference year)` and multiplies the reference annual cooling demand.

The base is currently `supplyTempSpaceCool` = 12 °C, which is a chilled-water supply temperature and has nothing to do with degree days. The issue proposes 26 °C, the room setpoint for DIN EN 16798-1 category II. Which base, and which limit, should npro use?

## Short answer / recommendation

- **Use base = limit = 18 °C (CDD18), as a dedicated parameter.** Don't reuse `supplyTempSpaceCool`. Don't use the room setpoint.
  - The degree-day base is an *outdoor* balance-point temperature: the outdoor temperature above which the building needs cooling. Internal and solar gains push that point well *below* the indoor setpoint (CIBSE TM41, ASHRAE/NREL variable-base method, degreedays.net). A 26 °C setpoint used as the base, applied to *daily means*, gives almost no degree days in Germany. npro's reference year has 8.2 K·d, and some weather years have 0, so the factor becomes noise or zero. That matches the theory: a setpoint is the wrong quantity for a base.
  - 18 °C (65 °F, 18.3 °C) is the most widely used international convention (ASHRAE). Germany's DWD publishes official cooling degree hours at 18 °C (and at 13 and 16 °C), with **no separate threshold**, so base = threshold. HLNUG (Hessen) uses 18.3 °C for its state cooling indicator, citing the 65 °F convention.
  - **Set base = limit.** DWD and ASHRAE both use a single temperature. ISO 15927-6 defines degree days with a base only, and says explicitly that a separate threshold "is not covered". The current 12/18 combination makes each day's contribution jump from 0 to 6 K when its mean crosses 18 °C. That makes the factor depend on how many days fall just above or below 18 °C, which is an artefact.
- **Possible alternatives, each with a cost:**
  - 22 °C (EEA/Copernicus pan-European CDD): even more sparse with German daily means.
  - Eurostat 21 °C base with a 24 °C threshold: almost never triggered in Germany, and it has the same jump problem.
  - DWD's 13 °C or 16 °C: these damp the factor towards 1.
- **Sensitivity is the real trade-off.** A lower base adds a large weather-independent offset, which damps the factor towards 1. A higher base amplifies year-to-year variation and degenerates near the top of the daily-mean distribution. CDD18 is in the usable middle for Germany: 188.6 K·d in npro's reference year.
- **Optional refinement, not needed now:** compute CDD from *hourly* temperatures (degree hours / 24), as DWD does. This picks up hot afternoons that daily means hide, and it is what makes higher bases workable. The base would still be 18 °C for comparability with DWD.

## Evidence per source

### Eurostat (energy statistics, `nrg_chdd`)
- Eurostat metadata: https://ec.europa.eu/eurostat/cache/metadata/en/nrg_chdd_esms.htm
  - The CDD base temperature is defined as "the highest daily mean air temperature not leading to indoor cooling", set to a constant 24 °C as a "general climatological approach".
  - The formula is `If Tm ≥ 24 °C then CDD = Σ(Tm − 21 °C) else 0`. Worked example: a daily mean of 26 °C gives 5, and 22 °C gives 0. So the claim **is verified: 24 °C threshold, 21 °C base**. Eurostat calls the 24 °C value the "base temperature", which is confusing terminology.
  - HDD uses the same pattern: a 15 °C threshold and an 18 °C base.
  - The page says the true base temperature "depends in principle on several factors associated with the building and the surrounding environment".
  - Eurostat republishes data from JRC's AGRI4CAST/MARS portal (25 km grid, daily from 1979, NUTS-3). I did not find a JRC methodology document that explains why 21/24 was chosen.

### DWD (Deutscher Wetterdienst)
- Dataset description (German): https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/cooling_degreehours/BESCHREIBUNG_derivgermany_techn_monthly_cooling_degreehours_cdh_recent_de.pdf
  - Monthly *Kühlgradstunden* are computed "im Sinne der ISO 15927-6 als kumulierte stündliche Temperaturdifferenzen zwischen Lufttemperatur und Referenztemperatur".
  - Reference temperatures are **13, 16 and 18 °C**, each in its own directory.
  - Only hours with air temperature above the reference temperature are counted, so the base equals the threshold.
  - DWD gives a caveat: cooling degree hours are only for "eine erste grobe Abschätzung des Kühlbedarfs", because humidity, enthalpy and solar radiation also matter (ISO 15927-6; VDI 3807-1). They "sind kein verläßlicher Index für den Energiebedarf zum Kühlen".
- English description: https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/cooling_degreehours/DESCRIPTION_derivgermany_techn_monthly_cooling_degreehours_cdh_recent_en.pdf
- Directory listing showing `cdh_13/`, `cdh_16/`, `cdh_18/`: https://opendata.dwd.de/climate_environment/CDC/derived_germany/techn/monthly/cooling_degreehours/
  - The CSV header reads `#Bezugstemperatur (Grad Celsius): 18`.
  - The CSVs also hold a `Kuehltage` count (number of cooling days).
- The per-folder description PDF under `cdh_13/recent/` is a mislabelled copy of the VDI 3807 *heating* degree-day text. Use the top-level PDFs above.

### Umweltbundesamt (UBA), DAS monitoring indicator BAU-I-3 "Kühlgradtage"
- https://www.umweltbundesamt.de/monitoring-zur-das/handlungsfelder/bauwesen/bau-i-3/indikator
  - Uses a threshold of **22 °C**, computed "in Anlehnung an ein von der EEA verwendetes Verfahren".
  - Days are weighted by whether Tmax, Tmean or Tmin exceeds 22 °C. This is the Spinoni/JRC-style method that uses min, mean and max temperatures.
  - Uses DWD stations for the three DIN 4108-2 summer climate regions.
- The UBA factsheet PDF (bau-i-3_indikator_kuehlgradtage.pdf) is cited in search results as saying that established VDI methods exist for heating degree days but not for cooling degree days. I could not fetch it (bot-blocked or 404), so this is **unverified directly**. HLNUG (below) says the same thing.

### HLNUG (Hessen state agency) indicator "Veränderung der Kühlgradtage"
- https://www.hlnug.de/fileadmin/dokumente/nachhaltigkeit/Klimafolgenindikatoren/2020/Kuehlgradtage.pdf
  - "orientiert sich an den Berechnungsvorschriften zur Ermittlung der Heizgradtage, da in Deutschland hierfür ein eingeführtes Verfahren (VDI) vorliegt. Dies ist für die Ermittlung von Kühlgradtagen bislang nicht der Fall."
  - Daily-mean method. A day counts if its mean is above the threshold, and contributes mean minus threshold, so base = threshold.
  - Threshold is **18.3 °C**: "orientiert sich an der in der internationalen Literatur häufig verwendeten Grenztemperatur von 65 °F". The reason given is comparability.

### EEA / Copernicus
- EEA CDD map: https://www.eea.europa.eu/en/analysis/maps-and-charts/cooling-degree-days
  - The base temperature is **22 °C**, "representative for assessing the energy demand at the pan-European scale".
  - Period is April to September. Inputs are daily min, mean and max temperatures. The full formulation is in an ETC-CCA technical paper.
  - The EEA notes that the threshold, period and formulation "can vary according to the local climate and applications".
- Copernicus CDS European climate indicators (sis-ecde-climate-indicators): https://cds.climate.copernicus.eu/datasets/sis-ecde-climate-indicators
  - CDD = "cumulative daily degrees above a 22 °C daily mean 2m air temperature". Taken from the search snippet; I did not open the page.

### DIN EN ISO 15927-6 (accumulated temperature differences)
- **Paywalled.** iso.org and the ANSI preview were blocked (403), so I only saw the BSI abstract: https://knowledge.bsigroup.com/products/hygrothermal-performance-of-buildings-calculation-and-presentation-of-climatic-data-accumulated-temperature-differences-degree-days (ISO page: https://www.iso.org/standard/35564.html)
  - Scope: definition, computation and presentation of accumulated temperature differences "used for assessing the energy used for space heating". Cooling is not in the stated scope, although DWD applies it in reverse for cooling.
  - It gives approximate methods from hourly or daily means, and for monthly values "to any base temperature". No base value is prescribed.
  - "In some countries, a threshold temperature different from the base temperature is used. ISO 15927-6 does not cover this."
- A search snippet attributed to the standard's introduction says that one base temperature can be an average for a building stock, while individual buildings may need their own base. **Unverified**: I did not see the full text.

### VDI 4710, VDI 2078, VDI 3807
- **All paywalled. I saw no full text.**
- VDI 4710 Blatt 3 covers t,x correlations of outdoor temperature and humidity for 15 German climate zones, not degree days: https://vdi.de/en/home/vdi-standards/details/vdi-4710-blatt-3-meteorological-data-for-the-building-services-tx-correlations-from-1991-to-2005-for-15-climatic-zones-in-germany
- VDI 4710 Blatt 2 (withdrawn) gave degree days for the 15 TRY regions, for the heating case only: https://dinmedia.de/en/technical-rule/vdi-4710-blatt-2/97382850
- VDI 2078 is a dynamic calculation of cooling load and room temperature. I found no public statement that it defines degree days, and the vdi.de page returned 404.
- VDI 3807-1 covers weather adjustment of consumption values using heating degree days: https://vdi.de/en/home/vdi-standards/details/vdi-3807-blatt-1-characteristic-consumption-values-for-buildings-fundamentals
- **Conclusion:** no German VDI/DIN rule defines a cooling-degree-day base temperature. HLNUG says so directly (quoted above).
- Note: npro's *heating* side uses base 20 °C and limit 15 °C, which is the VDI 3807 / VDI 4710 "Gradtagzahl G20/15" convention. A setpoint-like base with a lower threshold is a *heating* convention that relies on gains. It does not carry over symmetrically to cooling.

### ASHRAE
- ASHRAE Handbook Fundamentals 2017, ch. 14 (Climatic Design Information): https://handbook.ashrae.org/Handbooks/F17/IP/f17_ch14/f17_ch14_ip.aspx
  - Lists CDD and HDD at bases **50 °F and 65 °F** (10 °C and 18.3 °C), "useful in energy estimating methods", and also used for climate zones in Standard 169.
  - "50 and 65°F represent the most commonly used bases", but "calculation to other bases may be necessary".
  - Daily average minus base, summed over positive values only, so base = threshold.
- Variable-base (balance-point) degree-day method, NREL/SERI report: https://www.nrel.gov/docs/legosti/old/2435.pdf
  - Load is Q = 24·UA·DD(T_b), with T_b the building balance-point temperature. The fixed 65 °F base is too high for modern buildings because of better insulation, higher internal gains and lower setpoints.
  - **Seen only through a search snippet.** The host was unreachable from this sandbox.

### CIBSE TM41 "Degree-days: theory and application" (UK)
- Product page: https://www.cibse.org/knowledge-research/knowledge-portal/technical-memorandum-41-degree-days-theory-and-application-2006-pdf/
  - Free to CIBSE members only. I saw only the overview.
  - "the definition of the base temperature, which, in buildings, relates to the energy balance of the building and system". The same concept gives "the dual concepts of heating and cooling degree-days".
- Secondary explanation by degreedays.net (BizEE; not a standards body, but consistent with TM41): https://www.degreedays.net/base-temperature
  - The cooling base temperature is "the outside air temperature above which the building needs cooling" (the cooling balance point). It is *not* the thermostat setpoint.
  - "Internal gains lower the cooling base temperature."

## Key conceptual point: balance point vs setpoint

The degree-day method assumes cooling load ∝ (T_out − T_bal) whenever T_out > T_bal. The balance point is:

T_bal,cool ≈ T_setpoint,cool − (Q_internal + Q_solar) / UA

Internal and solar gains are positive, so T_bal is *below* the setpoint. For offices and residential buildings it is typically several kelvin below. Using the setpoint (26 °C) as the base ignores the gains and undercounts cooling days. This is the conceptual reason why CDD26 on daily means degenerates in npro.

Using the supply water temperature (12 °C) is wrong for a different reason: it is a plant parameter. It only works numerically because it lowers the base, which damps the factor.

The building-specific balance point is unknown for npro's aggregated demand. So the defensible choice is a published convention close to typical balance points: **18 °C** (ASHRAE 65 °F, DWD, HLNUG).

## Caveats / unverified items

- ISO 15927-6, VDI 4710, VDI 2078, VDI 3807 and CIBSE TM41 are paywalled. I saw only abstracts, scopes or overview pages. No VDI cooling-degree-day base was found anywhere, and HLNUG states that none exists.
- The NREL variable-base report and the UBA factsheet PDF could not be fetched. Their claims come from search snippets and are marked as such above.
- I did not find JRC's rationale for Eurostat's 21/24 °C choice.
- DWD itself warns that degree hours are a rough index for cooling, because humidity and solar radiation matter. Any temperature-only CDD factor has this limitation, whatever base is chosen.
- The 18 °C recommendation is a convention, not a derivation. If npro later gets building-type-specific gains, a per-type balance point would be more accurate. That is not needed for this issue.
- Numbers from the caller, not re-measured here: reference-year CDD on daily means is 542.6 K·d at base 12, 188.6 at base 18 and 8.2 at base 26. These are with limit 18. With base = limit = 18, the base-18 value is unchanged, because the current limit is already 18.
