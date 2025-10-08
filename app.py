"""Streamlit front-end for ScaleUp Model inputs."""
from __future__ import annotations

import io
import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

APP_TITLE = "ScaleUp Model – DAC Planning"
FIELD_DEFINITIONS = {
    "housing-volume": "Innenvolumen [m³]",
    "housing-material": "Material",
    "housing-temperature": "Max. Betriebstemperatur [°C]",
    "door-diameter": "Durchmesser [m]",
    "door-seal": "Dichtungsart",
    "door-close-time": "Schließzeit [s]",
    "adsorber-pressure-loss": "pressure loss coefficient δp/(l_adsorber)",
    "adsorber-capacity-curve": "capacity curve q(v,t,l_adsorber)",
    "adsorber-capture-efficiency": "capture efficiency curve (v,t)",
    "adsorber-structure-density": "adsorbent structure density ρ_struc [kg/m³]",
    "adsorber-bulk-density": "adsorbent bulk density ρ_ads [kg/m³]",
    "adsorber-sample-density": "total sample bulk density ρ_sample [kg/m³]",
    "adsorber-cp-ads": "specific heat capacity (adsorbent) c_p,ads [kJ/(kg·K)]",
    "adsorber-cp-struc": "specific heat capacity (structure) c_p,struc [kJ/(kg·K)]",
    "adsorber-energy-co2": "molar reaction energy for CO₂ E_reac,CO2 [kJ/(mol_CO2)]",
    "adsorber-open-area": "open area fraction φ_ads [%]",
    "adsorber-h2o-factor": "H₂O intake factor Φ_H2O/CO2 [kg_H2O/kg_CO2]",
    "adsorber-mass-ads": "mass of adsorbent on sample m_ads [kg]",
    "adsorber-volume": "geometric volume of the sample V_enc [m³]",
    "adsorber-mass-sample": "mass of sample m_sample [kg]",
}

NUMERIC_FIELDS = {key for key, label in FIELD_DEFINITIONS.items() if "curve" not in label}


def parse_upload(upload: bytes, filename: str) -> dict[str, Any]:
    """Support JSON/CSV uploads that mirror the web front-end semantics."""
    suffix = Path(filename).suffix.lower()

    if suffix == ".json":
        return json.loads(upload.decode("utf-8"))

    if suffix == ".csv":
        frame = pd.read_csv(io.StringIO(upload.decode("utf-8")))
        if frame.empty:
            raise ValueError("Leere CSV erhalten – bitte mindestens eine Datenzeile angeben.")
        return frame.iloc[0].to_dict()

    raise ValueError("Nur JSON oder CSV werden akzeptiert.")


def to_float(value: Any, default: float = 0.0) -> float:
    try:
        if value == "" or value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def main() -> None:
    st.set_page_config(page_title=APP_TITLE, page_icon="📊", layout="centered")
    st.title(APP_TITLE)
    st.caption("Lokale Streamlit-Oberfläche zur Erfassung von Eingabedaten für Adsorber und Modulplan.")

    with st.sidebar:
        st.header("Datenimport")
        upload = st.file_uploader("Upload JSON oder CSV", type=["json", "csv"], accept_multiple_files=False)
        uploaded_values: dict[str, Any] = {}
        if upload is not None:
            try:
                uploaded_values = parse_upload(upload.getvalue(), upload.name)
                st.success(f"{upload.name} erfolgreich importiert.")
            except Exception as error:  # noqa: BLE001
                st.error(str(error))
                uploaded_values = {}

    st.subheader("Adsorber Modul")
    col_a, col_b = st.columns(2)
    with col_a:
        housing_volume = st.number_input(
            FIELD_DEFINITIONS["housing-volume"], value=to_float(uploaded_values.get("housing-volume"))
        )
        housing_material = st.text_input(
            FIELD_DEFINITIONS["housing-material"], value=str(uploaded_values.get("housing-material", ""))
        )
        housing_temperature = st.number_input(
            FIELD_DEFINITIONS["housing-temperature"], value=to_float(uploaded_values.get("housing-temperature"))
        )
    with col_b:
        door_diameter = st.number_input(
            FIELD_DEFINITIONS["door-diameter"], value=to_float(uploaded_values.get("door-diameter"))
        )
        door_seal = st.text_input(FIELD_DEFINITIONS["door-seal"], value=str(uploaded_values.get("door-seal", "")))
        door_close_time = st.number_input(
            FIELD_DEFINITIONS["door-close-time"], value=to_float(uploaded_values.get("door-close-time"))
        )

    st.divider()
    st.subheader("Adsorber Parameter")
    param_values: dict[str, Any] = {}
    param_keys = list(FIELD_DEFINITIONS.keys())[6:]
    half = (len(param_keys) + 1) // 2
    columns = st.columns(2)

    for idx, field_key in enumerate(param_keys):
        column = columns[0] if idx < half else columns[1]
        with column:
            label = FIELD_DEFINITIONS[field_key]
            default_value = uploaded_values.get(field_key)
            if field_key in {"adsorber-capacity-curve", "adsorber-capture-efficiency"}:
                value = st.text_input(label, value=str(default_value or ""))
            else:
                value = st.number_input(label, value=to_float(default_value))
            param_values[field_key] = value

    st.divider()
    st.subheader("Zusammenfassung")
    collected = {
        "housing": {
            "volume": housing_volume,
            "material": housing_material,
            "temperature": housing_temperature,
        },
        "vacuum_doors": {
            "diameter": door_diameter,
            "seal": door_seal,
            "close_time": door_close_time,
        },
        "adsorber": param_values,
    }

    st.json(collected)

    json_blob = json.dumps(collected, indent=2, ensure_ascii=False).encode("utf-8")
    st.download_button(
        "Download JSON",
        data=json_blob,
        file_name="scaleup-inputs.json",
        mime="application/json",
        help="Exportiere die aktuellen Eingabedaten als JSON",
    )


if __name__ == "__main__":
    main()
