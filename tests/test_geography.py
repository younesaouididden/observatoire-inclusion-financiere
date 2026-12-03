from pipeline.geography import norm_key


def test_norm_key_matches_bam_datagov_and_hcp_spellings():
    # data.gov.ma 2025 vs HCP RGPH 2024 spellings of the same province
    assert norm_key("AGADIR-IDA -OU-TANANE") == norm_key("Préfecture d'Agadir-Ida-Ou-Tanane")
    assert norm_key("CHTOUKA- AIT BAHA") == norm_key("Province de Chtouka-Aït Baha")
    assert norm_key("EL KELÂA DES SRAGHNA") == norm_key("Province d'El Kelâa Des-Sraghna")
    assert norm_key("SKHIRATE- TÉMARA") == norm_key("Préfecture de Skhirate-Témara")
