from boaviztapi import config
from boaviztapi.utils.fuzzymatch import (
    AmbiguousNameError,
    best_name_matches,
    fuzzymatch_attr_from_pdf,
    fuzzymatch_attr_from_cpu_name,
    fuzzymatch_attr_from_gpu_name,
    fuzzymatch_cloud_instance_name,
)
import pytest


@pytest.mark.parametrize(
    "cpu_name_input, name, manufacturer, code_name, model_range, tdp, cores, threads, total_die_size, total_die_size_source, source",
    [
        (
            "Intel(R) Pentium(R) CPU G2030 @ 3.00GHz",
            "Intel Pentium G2030",
            "Intel",
            "Ivy Bridge",
            "Pentium G",
            None,
            None,
            None,
            None,
            None,
            "https://github.com/cloud-carbon-footprint/cloud-carbon-coefficients/tree/main/data",
        ),
        (
            "Intel(R) Core(TM) m7-6Y75 CPU @ 1.20GHz",
            "Intel Core m7-6Y75",
            "Intel",
            "Skylake",
            "Core m7",
            None,
            None,
            None,
            None,
            None,
            "https://github.com/cloud-carbon-footprint/cloud-carbon-coefficients/tree/main/data",
        ),
        (
            "AMD EPYC 7R32 48-Core Processor",
            "AMD EPYC 7R32",
            "AMD",
            "Rome",
            "EPYC",
            280,
            48,
            96,
            None,
            None,
            "https://docs.google.com/spreadsheets/d/1DqYgQnEDLQVQm5acMAhLgHLD8xXCG9BIrk-_Nv6jF3k/edit#gid=224728652",
        ),
        (
            "Intel(R) Xeon(R) CPU E5-2660 0 @ 2.20GHz",
            "Intel Xeon E5-2660",
            "Intel",
            "Sandy Bridge-EP",
            "Xeon E5",
            95,
            8,
            None,
            435,
            "io_die_size () + die_size (435 mm²)",
            "https://www.techpowerup.com/cpu-specs/xeon-e5-2660.c976",
        ),
        (
            "Intel(R) Xeon(R) CPU E5-2680 v2 @ 2.80GHz",
            "Intel Xeon E5-2680 v2",
            "Intel",
            "Ivy Bridge-EP",
            "Xeon E5",
            115,
            10,
            None,
            160,
            "io_die_size () + die_size (160 mm²)",
            "https://www.techpowerup.com/cpu-specs/xeon-e5-2680-v2.c1666",
        ),
        (
            "Intel(R) Celeron(R) CPU G3900 @ 2.80GHz",
            "Intel Celeron G3900",
            "Intel",
            "Skylake",
            "Celeron G",
            51,
            2,
            None,
            150,
            "io_die_size () + die_size (150 mm²)",
            "https://www.techpowerup.com/cpu-specs/celeron-g3900.c1855",
        ),
        (
            "Intel® Xeon™ CPU 3.20GHz",
            "Intel Xeon 3.20",
            "Intel",
            "Gallatin",
            "Xeon",
            97,
            1,
            None,
            237,
            "io_die_size () + die_size (237 mm²)",
            "https://www.techpowerup.com/cpu-specs/xeon-3-20.c298",
        ),
        (
            "Intel(R) Core(TM)2 Duo CPU     E8400  @ 3.00GHz",
            "Intel Core 2 Duo E8400",
            "Intel",
            "Wolfdale",
            "Core 2 Duo E",
            65,
            2,
            None,
            104,
            "io_die_size () + die_size (104 mm²)",
            "https://www.techpowerup.com/cpu-specs/core-2-duo-e8400.c467",
        ),
        (
            "AMD Athlon(tm) II X3 450 Processor",
            "AMD Athlon II X3 450",
            "AMD",
            "Rana",
            "Athlon II X3",
            95,
            3,
            None,
            169,
            "io_die_size () + die_size (169 mm²)",
            "https://www.techpowerup.com/cpu-specs/athlon-ii-x3-450.c697",
        ),
        (
            "Intel(R) Core(TM) i7-8550U CPU @ 1.80GHz",
            "Intel Core i7-8550U",
            "Intel",
            "Kaby Lake-R",
            "Core i7",
            15,
            4,
            None,
            123,
            "io_die_size () + die_size (123 mm²)",
            "https://www.techpowerup.com/cpu-specs/core-i7-8550u.c1974",
        ),
        (
            "AMD Ryzen 9 5900X 12-Core Processor",
            "AMD Ryzen 9 5900X",
            "AMD",
            "Vermeer",
            "Ryzen 9",
            105,
            12,
            None,
            205,
            "io_die_size (124 mm²) + die_size (81 mm²)",
            "https://www.techpowerup.com/cpu-specs/ryzen-9-5900x.c2363",
        ),
        (
            "AMD Ryzen 7 1700 Eight-Core Processor",
            "AMD Ryzen 7 1700",
            "AMD",
            "Zen",
            "Ryzen 7",
            65,
            8,
            None,
            213,
            "io_die_size () + die_size (213 mm²)",
            "https://www.techpowerup.com/cpu-specs/ryzen-7-1700.c1893",
        ),
    ],
)
def test_fuzzymatch_attr_from_cpu_name(
    cpu_specs_dataframe,
    cpu_name_input,
    name,
    manufacturer,
    code_name,
    model_range,
    tdp,
    cores,
    threads,
    total_die_size,
    total_die_size_source,
    source,
):
    assert (
        name,
        manufacturer,
        code_name,
        model_range,
        tdp,
        cores,
        threads,
        total_die_size,
        total_die_size_source,
        source,
    ) == fuzzymatch_attr_from_cpu_name(cpu_name_input, cpu_specs_dataframe)


def test_fuzzymatch_cpu(cpu_dataframe):
    assert (
        "broadwell"
        == fuzzymatch_attr_from_pdf("broadwel", "code_name", cpu_dataframe).lower()
    )
    assert fuzzymatch_attr_from_pdf("cevevvreceerf", "code_name", cpu_dataframe) is None


def test_fuzzymatch_ssd(ssd_dataframe):
    assert (
        "samsung"
        == fuzzymatch_attr_from_pdf("samesung", "manufacturer", ssd_dataframe).lower()
    )
    assert fuzzymatch_attr_from_pdf("deer", "manufacturer", ssd_dataframe) is None


def test_fuzzymatch_ram(ram_dataframe):
    assert (
        "samsung"
        == fuzzymatch_attr_from_pdf("samesung", "manufacturer", ram_dataframe).lower()
    )
    assert fuzzymatch_attr_from_pdf("4R", "manufacturer", ram_dataframe) is None


@pytest.mark.parametrize(
    "gpu_name_input, name, manufacturer, vram_dies, vram, die_surface, pwb_surface, distance_boat, distance_truck, distance_plane, mass_casing, mass_heatsink, mass, tdp, gpus_per_card, source",
    [
        (
            "H100 SXM 80GB",
            "NVIDIA H100 SXM 80GB",
            "NVIDIA",
            6,
            80.0,
            2810.4,
            296.37,
            19000.0,
            1000.0,
            0.0,
            0.78923,
            0.90077,
            1.69,
            700.0,
            1.0,
            None,
        ),
        (
            "NVIDIA H100 SXM",
            "NVIDIA H100 SXM 80GB",
            "NVIDIA",
            6,
            80.0,
            2810.4,
            296.37,
            19000.0,
            1000.0,
            0.0,
            0.78923,
            0.90077,
            1.69,
            700.0,
            1.0,
            None,
        ),
    ],
)
def test_fuzzymatch_attr_from_gpu_name(
    gpu_specs_dataframe,
    gpu_name_input,
    name,
    manufacturer,
    vram_dies,
    vram,
    die_surface,
    pwb_surface,
    distance_boat,
    distance_truck,
    distance_plane,
    mass_casing,
    mass_heatsink,
    mass,
    tdp,
    gpus_per_card,
    source,
):
    assert (
        name,
        manufacturer,
        vram_dies,
        vram,
        die_surface,
        pwb_surface,
        distance_boat,
        distance_truck,
        distance_plane,
        mass_casing,
        mass_heatsink,
        mass,
        tdp,
        gpus_per_card,
        source,
    ) == fuzzymatch_attr_from_gpu_name(gpu_name_input, gpu_specs_dataframe)


def test_fuzzymatch_gpu_not_found(gpu_specs_dataframe):
    assert fuzzymatch_attr_from_gpu_name("xyznotgpu123", gpu_specs_dataframe) is None


def test_best_name_matches_returns_every_tie(gpu_specs_dataframe):
    matches = best_name_matches("a100", gpu_specs_dataframe, 60)
    assert list(matches["name"]) == ["NVIDIA A100 PCIe 40GB", "NVIDIA A100 SXM4 40GB"]
    # Without unique=True (archetype references), the first tie is still picked.
    assert fuzzymatch_attr_from_gpu_name("a100", gpu_specs_dataframe)[0] == (
        "NVIDIA A100 PCIe 40GB"
    )


@pytest.mark.parametrize(
    "cpu_name, expected",
    [
        ("Intel Xeon E5-2670", "Intel Xeon E5-2670"),
        ("intel xeon e5-2670 v2", "Intel Xeon E5-2670 v2"),
    ],
)
def test_best_name_matches_prefers_the_exact_name(cpu_dataframe, cpu_name, expected):
    # "Intel Xeon E5-2670" is contained in its v2 and V3, so all three score 100.
    matches = best_name_matches(cpu_name, cpu_dataframe, 60)
    assert list(matches["name"]) == [expected]


def test_unique_match_raises_on_a_tie(gpu_specs_dataframe):
    with pytest.raises(AmbiguousNameError) as error:
        fuzzymatch_attr_from_gpu_name("a100", gpu_specs_dataframe, unique=True)

    assert error.value.candidates == ["NVIDIA A100 PCIe 40GB", "NVIDIA A100 SXM4 40GB"]
    assert str(error.value) == (
        "'a100' matches 2 GPUs equally well (NVIDIA A100 PCIe 40GB, "
        "NVIDIA A100 SXM4 40GB). Give the full name of the GPU."
    )


@pytest.mark.parametrize("gpu_name", ["NVIDIA A100 SXM4 40GB", "h100"])
def test_unique_match_without_a_tie(gpu_specs_dataframe, gpu_name):
    assert fuzzymatch_attr_from_gpu_name(gpu_name, gpu_specs_dataframe, unique=True)


def test_unique_match_without_any_match(gpu_specs_dataframe):
    assert (
        fuzzymatch_attr_from_gpu_name("xyznotgpu123", gpu_specs_dataframe, unique=True)
        is None
    )


def test_ambiguous_name_error_lists_up_to_the_configured_limit(
    cpu_dataframe, monkeypatch
):
    monkeypatch.setattr(config, "ambiguous_name_max_candidates", 3)
    with pytest.raises(AmbiguousNameError) as error:
        fuzzymatch_attr_from_cpu_name("ryzen 9", cpu_dataframe, unique=True)

    assert len(error.value.candidates) == 24
    assert str(error.value).startswith("'ryzen 9' matches 24 CPUs equally well (")
    assert "and 21 more)" in str(error.value)


# --- fuzzymatch_cloud_instance_name ---

AZURE_CANDIDATES = ["d2ads_v5", "d4ads_v5", "d8ads_v5", "d2as_v4", "d4as_v4"]


@pytest.mark.parametrize(
    "variant",
    [
        "D2ads_v5",
        "D2ads-v5",
        "D2ads V5",
        "Standard_D2ads_v5",
        "standard_d2ads_v5",
        "d2ads_v5",
        "d2adsv5",  # all separators removed
        "D2ads-V5",
    ],
)
def test_fuzzymatch_cloud_instance_normalization(variant):
    """All separator/case variants match without distance computation."""
    assert fuzzymatch_cloud_instance_name(variant, AZURE_CANDIDATES) == "d2ads_v5"


def test_fuzzymatch_cloud_instance_hamming():
    """Single-char substitution (equal length) resolves via Hamming."""
    # d3ads_v5 vs d2ads_v5 — 1-char diff, same length
    assert fuzzymatch_cloud_instance_name("d3ads_v5", AZURE_CANDIDATES) == "d2ads_v5"


def test_fuzzymatch_cloud_instance_levenshtein():
    """Length-differing typo resolves via Levenshtein."""
    # d2adsv5 vs d2ads_v5 — 1 insertion
    assert fuzzymatch_cloud_instance_name("d2adsv5", AZURE_CANDIDATES) == "d2ads_v5"


def test_fuzzymatch_cloud_instance_not_found():
    """Garbage name below threshold returns None."""
    assert fuzzymatch_cloud_instance_name("xyz_garbage_123", AZURE_CANDIDATES) is None
