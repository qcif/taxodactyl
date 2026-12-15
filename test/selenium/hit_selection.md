# Task 16 selected BLAST hit details

Per-sample justification for the fixed hit selections in
`test/selenium/hit_selection.json` (task 16, issue #380). Selection rules are in
`tasks/16_complete_selenium_report_assertions.md`, "Selected hit details".
Source reports: the November 23 run
(`/mnt/data/tests-wf-2/tests/2026-11-23_052042/tests/a6b58f1ab761dd04d3bfb3044ca4834/output`).
Identity and coverage are percentages.


To add a sample, review its source report and record its path and SHA-256
below. Apply the selection rules above. Record the reason for each choice
and add the sample ID to `hit_selection.json` with a list of objects such
as `{"rank": 1, "accession": "EXAMPLE"}`. Verify each one-based rank against
the displayed accession order before ingesting the reviewed fixture.

#### Scenario_01

Source: `query_001_Scenario_01/report_Scenario_01_2026-11-23_04_32_25.html`. SHA-256: `ce0390d99eab5f758bd2fa631c39690047c65a6e248659f7cd317d1f2e3cf9ca`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `OR347106` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | first-hit anchor; length 659, bitscore 1296.89, subject length 15365 |
| 5 | `OL539304` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 658 |
| 7 | `OR347078` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15362 |
| 17 | `MK492950` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 669 |
| 34 | `MT881730` | Spodoptera exigua; none | 99.80% / 100.00% | 1 | new species; length 659, bitscore 1296.89, subject length 702 |
| 68 | `MK492966` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 675 |
| 72 | `MK493020` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 689 |
| 76 | `MK493019` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 684 |
| 82 | `MT881754` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 694 |
| 98 | `OR145095` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 663 |
| 105 | `MK493021` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 680 |
| 112 | `MN068212` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 2508 |
| 161 | `MW666000` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 1536 |
| 195 | `PP230561` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15386 |
| 300 | `OR347176` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15400 |
| 316 | `XM_050707708` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 3490 |
| 333 | `MT679546` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15390 |
| 407 | `MT180097` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 713 |
| 416 | `OQ068443` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 709 |
| 466 | `MN427930` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15377 |

#### Scenario_02

Source: `query_002_Scenario_02/report_Scenario_02_2026-11-23_04_32_25.html`. SHA-256: `22eea50784f897253e4ce5e3272ad2914384c486a424f1615910046ea62b112d`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `KF919088` | Phyllocnistinae sp. BOLD:ABZ3983; genus | 100.00% / 100.00% | 1 | first-hit anchor; length 658, bitscore 1304.82, subject length 658 |
| 7 | `KT704097` | Phyllocnistis ampelopsiella; none | 97.90% / 87.40% | 1 | additional missing-rank pattern; length 575, bitscore 1045.14, subject length 579 |
| 43 | `KT142446` | Phyllocnistis sp. BOLD-2016; none | 96.40% / 83.30% | 1 | new species; length 548, bitscore 928.191, subject length 549 |
| 44 | `KF919100` | Phyllocnistinae sp. BOLD:ABV1053; genus | 95.40% / 99.80% | 1 | new species; length 657, bitscore 1064.97, subject length 658 |
| 46 | `MG469366` | Phyllocnistinae sp. BIOUG26649-D08; genus | 95.20% / 89.40% | 1 | new species; length 588, bitscore 944.049, subject length 588 |
| 51 | `KT700339` | Phyllocnistis vitegenella; none | 94.80% / 81.60% | 1 | new species; length 537, bitscore 842.954, subject length 540 |
| 81 | `KF919102` | Phyllocnistinae sp. BOLD:AAI3014; genus | 94.40% / 99.80% | 1 | new species; length 657, bitscore 1009.46, subject length 658 |
| 82 | `KR447786` | Phyllocnistis sp. BOLD:AAI3014; none | 94.40% / 92.90% | 1 | new species; length 611, bitscore 942.067, subject length 611 |
| 110 | `MG362844` | Phyllocnistis sp. BIOUG24400-D02; none | 94.30% / 85.60% | 1 | new species; length 563, bitscore 862.776, subject length 567 |
| 133 | `MG464849` | Phyllocnistis sp. BIOUG22738-D02; none | 93.20% / 91.20% | 1 | new species; length 600, bitscore 864.759, subject length 603 |
| 134 | `MG464443` | Phyllocnistis sp. BIOUG26729-C06; none | 93.20% / 88.90% | 1 | new species; length 585, bitscore 842.954, subject length 588 |
| 242 | `MW213046` | Phyllocnistis labyrinthella; none | 92.70% / 99.80% | 1 | new species; length 657, bitscore 922.244, subject length 658 |
| 248 | `MW211910` | Phyllocnistis xenia; none | 92.70% / 98.00% | 1 | new species; length 645, bitscore 906.386, subject length 647 |
| 314 | `KT142090` | Phyllocnistis populiella; none | 92.60% / 92.10% | 1 | new species; length 606, bitscore 844.936, subject length 606 |
| 327 | `KM539667` | Phyllocnistis sp. BOLD:AAF6337; none | 92.50% / 95.30% | 1 | new species; length 627, bitscore 870.706, subject length 629 |
| 388 | `MG358368` | Phyllocnistis sp. BIOUG23799-G05; none | 92.30% / 94.20% | 1 | new species; length 620, bitscore 848.901, subject length 621 |
| 400 | `MG362489` | Phyllocnistis sp. BIOUG23799-H07; none | 92.20% / 99.10% | 1 | new species; length 652, bitscore 888.546, subject length 652 |
| 435 | `MG363961` | Phyllocnistis sp. BIOUG22383-B12; none | 92.10% / 96.70% | 1 | new species; length 636, bitscore 866.741, subject length 636 |
| 466 | `HQ955692` | Lepidoptera sp. BOLD:AAD7979; family, genus | 91.60% / 99.80% | 1 | additional missing-rank pattern; length 657, bitscore 866.741, subject length 658 |
| 481 | `NC_053760` | Phyllocnistis citrella; none | 91.50% / 100.00% | 1 | new gaps, species; length 658, bitscore 860.794, subject length 15416 |

#### Scenario_03

Source: `query_003_Scenario_03/report_Scenario_03_2026-11-23_04_32_25.html`. SHA-256: `8ea9b108bbcc74898ba9965b54bf33e7d613944a85a3b80a3fa2a702b2312289`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MW499644` | Leptidea sinapis; none | 100.00% / 100.00% | 1 | first-hit anchor; length 652, bitscore 1292.93, subject length 658 |
| 106 | `GU669777` | Erebia pandrose; none | 99.80% / 99.50% | 1 | new species; length 649, bitscore 1279.05, subject length 652 |
| 250 | `GU676968` | Lepidoptera sp. BOLD:AAA6298; family, genus | 98.50% / 100.00% | 1 | additional missing-rank pattern; length 652, bitscore 1215.62, subject length 658 |
| 260 | `EF599642` | Leptidea reali; none | 97.40% / 94.30% | 1 | new species, strand; length 615, bitscore 1092.72, subject length 640 |
| 288 | `PX875799` | Leptidea darvazensis; none | 97.20% / 86.80% | 1 | new species; length 566, bitscore 995.588, subject length 569 |
| 346 | `MZ627290` | Leptidea juvernica; none | 97.00% / 90.80% | 1 | new species; length 592, bitscore 1031.27, subject length 595 |
| 407 | `JF512719` | Leptidea lactea; none | 95.90% / 100.00% | 1 | new species; length 652, bitscore 1090.74, subject length 658 |
| 436 | `NC_022686` | Leptidea morsei; none | 94.60% / 100.00% | 1 | new species; length 652, bitscore 1015.41, subject length 15122 |
| 441 | `FJ663711` | Leptidea amurensis; none | 94.60% / 84.80% | 1 | new species; length 553, bitscore 858.812, subject length 556 |
| 445 | `HM390547` | Noctuidae sp. BOLD:AAG6136; genus | 89.10% / 99.80% | 1 | additional missing-rank pattern; length 651, bitscore 727.983, subject length 658 |
| 447 | `OQ518947` | Ticherra acte; none | 89.00% / 100.00% | 1 | new species; length 652, bitscore 722.036, subject length 667 |
| 448 | `NC_080336` | Graphium eurous; none | 89.00% / 99.80% | 1 | new species; length 651, bitscore 720.054, subject length 15222 |
| 460 | `HQ949729` | Crioa hades; none | 88.80% / 100.00% | 1 | new species; length 652, bitscore 706.178, subject length 658 |
| 462 | `KM540173` | Chionodes occlusa; none | 88.80% / 97.10% | 1 | new species; length 633, bitscore 692.302, subject length 636 |
| 480 | `OQ064103` | Lophoptera huma; none | 88.70% / 97.50% | 1 | new species; length 636, bitscore 690.32, subject length 640 |
| 483 | `OQ199890` | Lophoptera sp.; none | 88.60% / 100.00% | 1 | new species; length 652, bitscore 698.249, subject length 658 |
| 484 | `KX843668` | Echeta rhodoptera; none | 88.60% / 99.20% | 1 | new species; length 647, bitscore 696.266, subject length 658 |
| 493 | `MF102892` | Datana angusii; none | 88.50% / 99.80% | 1 | new species; length 651, bitscore 696.266, subject length 658 |
| 497 | `MW549197` | Graphium mullah; none | 88.50% / 99.80% | 1 | new species; length 651, bitscore 696.266, subject length 15240 |
| 499 | `JN271143` | Scrobipalpa vasconiella; none | 88.40% / 100.00% | 1 | new species; length 652, bitscore 690.32, subject length 658 |

#### Scenario_04

Source: `query_004_Scenario_04/report_Scenario_04_2026-11-23_04_32_25.html`. SHA-256: `a407e98c6c5aeba360f0d21dba56b1f75c37499686fa3edeff721c48ca43008b`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `PV031759` | Bruchophagus muli; none | 98.50% / 100.00% | 1 | first-hit anchor; length 650, bitscore 1211.65, subject length 675 |
| 2 | `HM573979` | Neochrysocharis chlorogaster; none | 85.90% / 66.60% | 1 | new species; length 433, bitscore 375.14, subject length 701 |
| 4 | `MF905679` | Eurytomidae sp. BIOUG21119-G11; genus | 85.70% / 99.70% | 1 | additional missing-rank pattern; length 648, bitscore 549.579, subject length 652 |
| 6 | `PQ313193` | Torymidae sp.; genus | 85.50% / 92.20% | 1 | new species; length 599, bitscore 492.093, subject length 652 |
| 12 | `PV031744` | Aximopsis sp. 4 YMZ-2025a; none | 85.10% / 73.40% | 1 | new species; length 477, bitscore 383.069, subject length 487 |
| 15 | `MG483470` | Eulophidae sp. BIOUG03060-G07; genus | 85.10% / 59.70% | 1 | new gaps, species; length 388, bitscore 309.725, subject length 457 |
| 16 | `MG376356` | Pteromalidae sp. BIOUG23059-D12; genus | 84.90% / 86.00% | 1 | new species; length 559, bitscore 436.59, subject length 606 |
| 21 | `KM825924` | Eupodidae sp. BOLD:ACJ7499; genus | 84.80% / 24.80% | 1 | new species; length 161, bitscore 123.392, subject length 556 |
| 29 | `KM560460` | Hymenoptera sp. BOLD:ACC3882; family, genus | 84.50% / 99.70% | 1 | additional missing-rank pattern; length 648, bitscore 488.129, subject length 652 |
| 123 | `MF956372` | Didactyliocerus dispar; none | 84.00% / 94.60% | 1 | new species; length 615, bitscore 436.59, subject length 1380 |
| 154 | `MH928724` | Mymaridae sp. INDOBIOSYS-CCDB25313-H04; genus | 84.00% / 78.20% | 1 | new species; length 508, bitscore 365.228, subject length 554 |
| 163 | `PV944215` | unavailable; all | 83.90% / 99.70% | 1 | additional missing-rank pattern; length 648, bitscore 454.43, subject length 679 |
| 226 | `OQ302715` | Tetramesa sp. 12 CVS-2023a; none | 83.80% / 67.10% | 1 | new species; length 436, bitscore 301.796, subject length 447 |
| 337 | `KR805667` | Eulophidae sp. BOLD-2016; genus | 83.10% / 90.30% | 1 | new species; length 587, bitscore 373.158, subject length 594 |
| 426 | `NC_082111` | Blastothrix speciosa; none | 82.40% / 100.00% | 1 | new species, strand; length 650, bitscore 379.104, subject length 17160 |
| 439 | `KR792764` | Copidosoma floridanum; none | 82.40% / 81.70% | 1 | new species; length 531, bitscore 311.707, subject length 588 |
| 458 | `JQ756569` | Seres solweziensis; none | 82.10% / 96.20% | 1 | new species; length 625, bitscore 353.335, subject length 1451 |
| 480 | `MZ384697` | Tetrastichus argutus; none | 81.60% / 86.50% | 1 | new species; length 562, bitscore 291.885, subject length 590 |
| 483 | `MG337772` | Eulophidae sp. BIOUG25531-B07; genus | 81.40% / 99.70% | 1 | new species; length 648, bitscore 327.565, subject length 652 |
| 499 | `KM563236` | Mymaridae sp. BOLD:ABV2812; genus | 81.10% / 93.10% | 1 | new species; length 605, bitscore 291.885, subject length 610 |

#### Scenario_05

Source: `query_005_Scenario_05/report_Scenario_05_2026-11-23_04_32_25.html`. SHA-256: `28e8945aa14c36495f5045fa5c7affadec3aeb4b90e5ef187fa38ea3cdea5b10`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MW664762` | Aedes malayensis; none | 97.90% / 90.20% | 1 | first-hit anchor; length 618, bitscore 1122.45, subject length 618 |
| 6 | `AB738126` | Aedes riversi; none | 97.50% / 95.00% | 1 | new species; length 651, bitscore 1164.08, subject length 658 |
| 47 | `OQ908965` | Aedes scutellaris; none | 96.80% / 69.50% | 1 | new species; length 476, bitscore 825.113, subject length 681 |
| 55 | `AB738096` | Aedes daitensis; none | 96.40% / 96.10% | 1 | new species; length 658, bitscore 1114.52, subject length 658 |
| 56 | `MW664782` | Aedes polynesiensis; none | 95.00% / 90.20% | 1 | new species; length 618, bitscore 979.73, subject length 618 |
| 83 | `KX052476` | Culicidae sp. sc_05960; genus | 94.70% / 88.00% | 1 | additional missing-rank pattern; length 603, bitscore 942.067, subject length 605 |
| 113 | `KX052496` | Culicidae sp. sc_00010; genus | 94.30% / 94.20% | 1 | new species; length 645, bitscore 989.641, subject length 647 |
| 115 | `JQ235743` | Toxorhynchites amboinensis; none | 94.10% / 97.10% | 1 | new species; length 665, bitscore 1009.46, subject length 669 |
| 143 | `PV474101` | Aedes katherinensis; none | 93.20% / 89.80% | 1 | new species; length 615, bitscore 886.564, subject length 615 |
| 149 | `PX499749` | Aedes vittatus; none | 91.30% / 98.50% | 1 | new species; length 675, bitscore 870.706, subject length 675 |
| 169 | `NC_050044` | Aedes flavopictus; none | 91.10% / 100.00% | 1 | new species; length 685, bitscore 874.67, subject length 16060 |
| 176 | `KJ940591` | Aedes mcintoshi; none | 91.00% / 94.50% | 1 | new species; length 647, bitscore 823.131, subject length 1448 |
| 184 | `PQ788195` | Aedes lineatopennis; none | 90.90% / 96.40% | 1 | new species; length 660, bitscore 833.043, subject length 663 |
| 201 | `KU543671` | Phagomyia cogilli; none | 90.90% / 93.10% | 1 | new species, strand; length 638, bitscore 805.291, subject length 638 |
| 265 | `KC250445` | Aedes cretinus; none | 90.70% / 95.30% | 1 | new species; length 653, bitscore 811.238, subject length 658 |
| 481 | `PX852270` | Heizmannia lii; none | 90.20% / 99.90% | 1 | new species; length 684, bitscore 825.113, subject length 15449 |
| 482 | `MW321937` | Aedes annandalei; none | 90.10% / 98.80% | 1 | new species; length 677, bitscore 821.149, subject length 677 |
| 485 | `MZ230356` | Aedes galloisi; none | 90.10% / 96.10% | 1 | new species; length 658, bitscore 789.433, subject length 658 |
| 492 | `NC_028025` | Haemagogus janthinomys; none | 89.70% / 100.00% | 1 | new gaps, species; length 685, bitscore 795.38, subject length 15698 |
| 496 | `XR_009995791` | Aedes albopictus; none | 89.60% / 100.00% | 1 | new species; length 685, bitscore 795.38, subject length 2802 |

#### barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300

Source: `query_006_barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300/report_barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300_2026-11-23_04_32_25.html`. SHA-256: `282bd6cd90fd25ad995f860715c71d7e406e99ef92726236d2940e01a49ee5e5`.

20 selected from 170 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `LC746750` | Vitivirus epsilonvitis; domain | 100.00% / 100.00% | 1 | first-hit anchor; length 195, bitscore 387.033, subject length 7546 |
| 2 | `JX570675` | Vitivirus epsilonvitis; domain | 100.00% / 100.00% | 1 | numeric spread; length 195, bitscore 387.033, subject length 992 |
| 3 | `LT860202` | Vitivirus epsilonvitis; domain | 100.00% / 73.30% | 1 | numeric spread; length 143, bitscore 283.956, subject length 269 |
| 4 | `KF588030` | Vitivirus epsilonvitis; domain | 100.00% / 19.50% | 1 | numeric spread; length 38, bitscore 75.8181, subject length 600 |
| 31 | `KF029751` | Vitivirus epsilonvitis; domain | 99.10% / 57.40% | 1 | numeric spread; length 112, bitscore 214.576, subject length 1101 |
| 41 | `AB432911` | Vitivirus epsilonvitis; domain | 99.00% / 100.00% | 1 | numeric spread; length 195, bitscore 371.175, subject length 3228 |
| 47 | `MT324251` | Vitivirus epsilonvitis; domain | 98.90% / 46.20% | 1 | numeric spread; length 90, bitscore 170.967, subject length 765 |
| 61 | `MW309646` | Vitivirus epsilonvitis; domain | 98.50% / 100.00% | 1 | numeric spread; length 195, bitscore 363.246, subject length 6446 |
| 74 | `KR062097` | Vitivirus epsilonvitis; domain | 97.90% / 100.00% | 1 | numeric spread; length 195, bitscore 355.317, subject length 676 |
| 75 | `ON236628` | Vitivirus epsilonvitis; domain | 97.50% / 62.60% | 1 | numeric spread; length 122, bitscore 218.541, subject length 294 |
| 76 | `MW309653` | Vitivirus epsilonvitis; domain | 97.40% / 100.00% | 1 | numeric spread; length 195, bitscore 347.388, subject length 7615 |
| 77 | `LT960629` | Vitivirus epsilonvitis; domain | 97.40% / 19.50% | 1 | numeric spread; length 38, bitscore 67.889, subject length 600 |
| 79 | `OP893978` | Vitivirus GVL; domain | 95.90% / 37.90% | 1 | numeric spread; length 74, bitscore 123.392, subject length 7615 |
| 81 | `MH681991` | Vitivirus GVL; domain | 95.00% / 41.00% | 1 | numeric spread; length 80, bitscore 127.357, subject length 7584 |
| 87 | `MK017719` | Vitivirus GVL; domain | 94.20% / 44.10% | 1 | numeric spread; length 86, bitscore 131.321, subject length 271 |
| 97 | `PX438521` | Vitivirus GVL; domain | 93.10% / 44.60% | 1 | numeric spread; length 87, bitscore 125.375, subject length 7636 |
| 160 | `MW309647` | Vitivirus epsilonvitis; domain | 91.90% / 44.10% | 1 | numeric spread; length 86, bitscore 115.463, subject length 6229 |
| 168 | `MT456280` | Vitivirus GVL; domain | 89.10% / 51.80% | 1 | numeric spread; length 101, bitscore 113.481, subject length 260 |
| 169 | `MW309783` | Vitivirus GVL; domain | 87.80% / 62.60% | 1 | new gaps, species; length 122, bitscore 123.392, subject length 7645 |
| 170 | `OP893977` | Vitivirus GVL; domain | 86.10% / 62.60% | 1 | numeric spread; length 122, bitscore 107.534, subject length 7546 |

#### barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653

Source: `query_007_barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653/report_barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653_2026-11-23_04_32_25.html`. SHA-256: `7dabe0a63d08ce91b9c7c958658e5a8ac07238cd98ecb9bab8a1b8a09d61ff34`.

20 selected from 173 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `OR889801` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 96.20% / 71.40% | 1 | first-hit anchor; length 130, bitscore 218.541, subject length 434 |
| 2 | `PP915795` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 96.20% / 71.40% | 1 | new strand; length 130, bitscore 218.541, subject length 433 |
| 6 | `MG662374` | Apple hammerhead viroid-like RNA; domain, kingdom, phylum, class, order, family, genus | 95.40% / 71.40% | 1 | additional missing-rank pattern; length 130, bitscore 210.612, subject length 434 |
| 11 | `MF402931` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 95.10% / 100.00% | 1 | numeric spread; length 182, bitscore 289.902, subject length 433 |
| 26 | `OR043664` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 94.10% / 100.00% | 1 | numeric spread; length 182, bitscore 274.044, subject length 327 |
| 34 | `MW316936` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 93.10% / 71.40% | 1 | numeric spread; length 130, bitscore 186.825, subject length 364 |
| 43 | `MK188687` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 91.40% / 100.00% | 1 | numeric spread; length 182, bitscore 234.399, subject length 434 |
| 47 | `PQ683320` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 91.20% / 61.50% | 1 | numeric spread; length 112, bitscore 143.215, subject length 434 |
| 50 | `OR020603` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 90.90% / 100.00% | 1 | numeric spread; length 182, bitscore 226.47, subject length 214 |
| 83 | `ON593772` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 89.30% / 95.60% | 1 | numeric spread; length 174, bitscore 194.754, subject length 388 |
| 120 | `MW316932` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.60% / 94.50% | 1 | numeric spread; length 172, bitscore 182.86, subject length 220 |
| 123 | `ON593776` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.50% / 61.50% | 1 | numeric spread; length 112, bitscore 119.428, subject length 383 |
| 136 | `ON972813` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.10% / 100.00% | 1 | numeric spread; length 182, bitscore 186.825, subject length 458 |
| 145 | `ON593767` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.10% / 100.00% | 1 | numeric spread; length 182, bitscore 186.825, subject length 308 |
| 147 | `MH049333` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.10% / 90.10% | 1 | numeric spread; length 164, bitscore 167.002, subject length 406 |
| 156 | `LC899177` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 87.00% / 86.80% | 1 | numeric spread; length 158, bitscore 147.18, subject length 288 |
| 163 | `ON593774` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 86.30% / 85.70% | 1 | numeric spread; length 156, bitscore 135.286, subject length 391 |
| 169 | `ON593765` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 85.40% / 90.10% | 1 | numeric spread; length 164, bitscore 129.339, subject length 433 |
| 171 | `MG662375` | Apple hammerhead viroid-like RNA; domain, kingdom, phylum, class, order, family, genus | 84.70% / 73.60% | 1 | numeric spread; length 134, bitscore 99.6052, subject length 419 |
| 173 | `PP133247` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 83.80% / 97.80% | 1 | numeric spread; length 178, bitscore 117.446, subject length 437 |

#### barcode_71_RID8937-1_MOL-016_cluster_14_RC424

Source: `query_008_barcode_71_RID8937-1_MOL-016_cluster_14_RC424/report_barcode_71_RID8937-1_MOL-016_cluster_14_RC424_2026-11-23_04_32_25.html`. SHA-256: `db12d232844dbd70a5a19ed4bcd6aa542f60a66d9380bb3c7c3c49f8bc18640d`.

2 selected from 2 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `XM_070154973` | Nicotiana sylvestris; none | 100.00% / 14.20% | 1 | first-hit anchor; length 38, bitscore 75.8181, subject length 1251 |
| 2 | `XM_070160998` | Nicotiana sylvestris; none | 83.60% / 59.60% | 1 | numeric spread; length 159, bitscore 109.517, subject length 1776 |

#### barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62

Source: `query_009_barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62/report_barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62_2026-11-23_04_32_25.html`. SHA-256: `369ba1970e9b82f205908bd45a467234b43bb196a525237c3ffa80a355e01c32`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `CP089924` | Lysobacter sp. 5GHs7-4; none | 91.40% / 46.60% | 1 | first-hit anchor; length 326, bitscore 424.696, subject length 4709885 |
| 2 | `CP072597` | Lysobacter sp. K5869; none | 90.70% / 46.10% | 1 | new species; length 322, bitscore 400.909, subject length 5968034 |
| 8 | `CP042218` | Luteimonas granuli; none | 89.70% / 41.50% | 1 | new species; length 290, bitscore 337.477, subject length 2917404 |
| 16 | `CP117873` | Lysobacter enzymogenes; none | 88.80% / 46.10% | 1 | new species; length 322, bitscore 353.335, subject length 6363714 |
| 17 | `CP064002` | Xanthomonas translucens; none | 88.60% / 46.80% | 2 | new species, strand; length 327, bitscore 393.4723, subject length 4626215 |
| 57 | `CP061714` | Luteimonas sp. MC1825; none | 87.90% / 56.70% | 3 | new hsp_count, species, strand; length 396, bitscore 487.1304, subject length 2915489 |
| 60 | `CP076250` | Xanthomonas graminis; none | 87.70% / 46.80% | 2 | new species, strand; length 327, bitscore 363.73850000000004, subject length 4792655 |
| 61 | `CP170548` | Pseudoxanthomonas sp. UC29_72; none | 87.60% / 100.00% | 1 | new species; length 699, bitscore 692.302, subject length 4316600 |
| 67 | `LC919038` | Xanthomonas sp.; none | 87.40% / 46.40% | 1 | new species; length 324, bitscore 317.654, subject length 865 |
| 74 | `CP060820` | Agrilutibacter terrestris; none | 87.10% / 43.30% | 1 | new species; length 303, bitscore 291.885, subject length 3148097 |
| 234 | `CP022263` | Xanthomonas citri; none | 86.60% / 47.40% | 1 | new species; length 331, bitscore 299.814, subject length 5446452 |
| 239 | `AY055110` | Xanthomonas oryzae; none | 86.60% / 43.30% | 1 | new species, strand; length 303, bitscore 276.027, subject length 100258 |
| 245 | `CP083376` | Pseudoxanthomonas sp. X-1; none | 86.40% / 100.00% | 1 | new species; length 699, bitscore 628.869, subject length 4517037 |
| 437 | `KY432568` | Xanthomonas sacchari; none | 85.70% / 52.80% | 1 | new species; length 369, bitscore 311.707, subject length 2463 |
| 449 | `CP071517` | Lysobacter arenosi; none | 85.70% / 45.90% | 1 | new species; length 321, bitscore 272.062, subject length 3947892 |
| 450 | `CP134270` | Lysobacter capsici; none | 85.50% / 55.80% | 1 | new species; length 390, bitscore 321.619, subject length 6331540 |
| 492 | `EU498974` | Xanthomonas vasicola; none | 85.40% / 46.80% | 1 | new species; length 327, bitscore 268.098, subject length 865 |
| 497 | `CP019797` | Stenotrophomonas acidaminiphila; none | 85.20% / 51.50% | 1 | new species; length 360, bitscore 285.938, subject length 3660864 |
| 499 | `CP003093` | Pseudoxanthomonas spadix; none | 84.40% / 100.00% | 2 | new gaps, hsp_count, species, strand; length 699, bitscore 536.1947, subject length 3452554 |
| 500 | `CP002446` | Pseudoxanthomonas suwonensis; none | 84.30% / 61.10% | 1 | new species; length 427, bitscore 307.743, subject length 3419049 |

#### barcode_83_P59_Potyviridae_cluster_0_RC205

Source: `query_010_barcode_83_P59_Potyviridae_cluster_0_RC205/report_barcode_83_P59_Potyviridae_cluster_0_RC205_2026-11-23_04_32_25.html`. SHA-256: `ebc39c354c346282e026be6aa528501a0d628f055a5acef0bd833218b36942e7`.

20 selected from 500 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `FJ597646` | Potyvirus batataplumei; domain | 100.00% / 18.00% | 1 | first-hit anchor; length 327, bitscore 648.692, subject length 327 |
| 7 | `AJ781776` | Potyvirus batataplumei; domain | 98.80% / 100.00% | 1 | numeric spread; length 1813, bitscore 3427.82, subject length 1814 |
| 10 | `PP887958` | Potyvirus batataplumei; domain | 98.70% / 54.30% | 1 | numeric spread; length 984, bitscore 1847.96, subject length 984 |
| 54 | `AM050890` | Potyvirus batataplumei; domain | 98.10% / 74.60% | 1 | numeric spread; length 1353, bitscore 2480.3, subject length 1356 |
| 61 | `MG656422` | Potyvirus batataplumei; domain | 98.00% / 99.70% | 2 | new strand; length 1808, bitscore 3378.7616000000003, subject length 10892 |
| 114 | `OR829289` | Potyvirus batataplumei; domain | 96.30% / 87.30% | 1 | numeric spread; length 1583, bitscore 2670.6, subject length 10585 |
| 124 | `ON055393` | Potyvirus duobatatae; domain | 95.70% / 29.70% | 2 | new species; length 538, bitscore 885.0740000000001, subject length 10731 |
| 130 | `KR605478` | Potyvirus batataplumei; domain | 95.50% / 41.50% | 1 | numeric spread; length 753, bitscore 1223.55, subject length 777 |
| 142 | `AJ515378` | Potyvirus batataplumei; domain | 95.00% / 89.60% | 1 | numeric spread; length 1624, bitscore 2597.26, subject length 1627 |
| 155 | `MT270381` | Potyvirus gebatatae; domain | 94.60% / 46.30% | 4 | new hsp_count, species, strand; length 839, bitscore 1308.2794, subject length 10738 |
| 174 | `EF990654` | Potyvirus batataplumei; domain | 94.20% / 26.60% | 1 | numeric spread; length 483, bitscore 735.912, subject length 483 |
| 290 | `AB509460` | Potyvirus batataplumei; domain | 91.80% / 64.80% | 1 | numeric spread; length 1175, bitscore 1568.46, subject length 1176 |
| 346 | `MN728808` | Ipomoea batatas potyvirus; domain | 91.50% / 99.40% | 1 | new species; length 1802, bitscore 2359.39, subject length 11004 |
| 434 | `AB438224` | Potyvirus batataplumei; domain | 90.60% / 98.10% | 1 | numeric spread; length 1778, bitscore 2200.8, subject length 1781 |
| 439 | `AJ010699` | Potyvirus batataplumei; domain | 90.50% / 51.40% | 1 | numeric spread; length 931, bitscore 1142.28, subject length 945 |
| 443 | `MT270351` | Potyvirus cebatatae; domain | 89.90% / 81.50% | 2 | new gaps, hsp_count, species, strand; length 1477, bitscore 1739.427, subject length 10823 |
| 452 | `JQ073713` | Potyvirus cebatatae; domain | 87.80% / 34.70% | 1 | numeric spread; length 630, bitscore 638.781, subject length 1107 |
| 463 | `EF155977` | Potyvirus batataplumei; domain | 86.70% / 42.60% | 1 | numeric spread; length 773, bitscore 716.089, subject length 4332 |
| 493 | `MH023309` | Potyvirus cebatatae; domain | 86.10% / 41.10% | 1 | numeric spread; length 746, bitscore 654.639, subject length 9827 |
| 500 | `AF439637` | Potyvirus batataplumei; domain | 85.30% / 56.50% | 1 | numeric spread; length 1025, bitscore 827.096, subject length 1265 |

#### barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199

Source: `query_011_barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199/report_barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199_2026-11-23_04_32_25.html`. SHA-256: `5f14e9b74ccc65476045897551a94e8252108c77285b39a9255909a35947f876`.

20 selected from 244 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `AE008923` | Xanthomonas citri; none | 100.00% / 100.00% | 1 | first-hit anchor; length 491, bitscore 973.783, subject length 5175554 |
| 4 | `CP062255` | Xanthomonas sp. WG16; none | 100.00% / 100.00% | 1 | new species; length 491, bitscore 973.783, subject length 5174971 |
| 33 | `CP186118` | Xanthomonas citri; none | 100.00% / 100.00% | 1 | numeric spread; length 491, bitscore 973.783, subject length 5377088 |
| 120 | `CP072265` | Xanthomonas citri; none | 99.40% / 100.00% | 1 | numeric spread; length 491, bitscore 948.014, subject length 5506719 |
| 150 | `CP195182` | Xanthomonas citri; none | 99.20% / 100.00% | 1 | numeric spread; length 491, bitscore 940.085, subject length 4807373 |
| 169 | `CP090568` | Xanthomonas citri; none | 99.00% / 100.00% | 1 | numeric spread; length 491, bitscore 932.156, subject length 5300758 |
| 172 | `CP079709` | Xanthomonas citri; none | 98.60% / 100.00% | 1 | numeric spread; length 491, bitscore 916.298, subject length 5088472 |
| 187 | `CP023294` | Xanthomonas citri; none | 97.50% / 99.60% | 2 | new hsp_count, strand; length 489, bitscore 1745.376, subject length 5182257 |
| 203 | `CP020992` | Xanthomonas citri; none | 97.50% / 99.60% | 1 | numeric spread; length 489, bitscore 872.688, subject length 4998005 |
| 217 | `CP167230` | Xanthomonas axonopodis; none | 97.30% / 99.60% | 1 | new species; length 489, bitscore 864.759, subject length 5327482 |
| 219 | `CP167834` | Xanthomonas axonopodis; none | 96.90% / 100.00% | 1 | numeric spread; length 491, bitscore 852.865, subject length 5172825 |
| 220 | `CP167863` | Xanthomonas sp. NCPPB 1068; none | 90.60% / 99.40% | 1 | new species; length 488, bitscore 601.118, subject length 4863901 |
| 221 | `CP051651` | Xanthomonas campestris; none | 89.70% / 100.00% | 1 | numeric spread; length 491, bitscore 569.402, subject length 4955824 |
| 222 | `CP018728` | Xanthomonas hortorum; none | 87.00% / 70.50% | 1 | numeric spread; length 346, bitscore 329.548, subject length 5158913 |
| 225 | `CP107241` | Xanthomonas hortorum; none | 86.30% / 71.30% | 1 | numeric spread; length 350, bitscore 313.69, subject length 5620549 |
| 226 | `CP168190` | Xanthomonas hortorum; none | 85.40% / 71.30% | 1 | numeric spread; length 350, bitscore 287.92, subject length 5733109 |
| 230 | `LR990730` | Xanthomonas hydrangeae; none | 85.40% / 71.30% | 1 | new species; length 350, bitscore 287.92, subject length 5359476 |
| 232 | `CP168173` | Xanthomonas hortorum; none | 85.40% / 70.50% | 1 | new gaps, species, strand; length 346, bitscore 283.956, subject length 5461665 |
| 234 | `LR877303` | Xanthomonas arboricola; none | 84.80% / 98.60% | 1 | new species; length 484, bitscore 371.175, subject length 4987644 |
| 239 | `CP155964` | Xanthomonas campestris; none | 84.00% / 98.60% | 1 | new species; length 484, bitscore 337.477, subject length 4959504 |

#### barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263

Source: `query_012_barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263/report_barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263_2026-11-23_04_32_25.html`. SHA-256: `7aefc79f7dbf354a67db4010e49a1ec5a20dba0ef734d70736067461b4c69b7f`.

20 selected from 101 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `OR031870` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | first-hit anchor; length 182, bitscore 353.335, subject length 7214 |
| 3 | `OR031875` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | numeric spread; length 182, bitscore 353.335, subject length 7495 |
| 5 | `NC_040545` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | numeric spread; length 182, bitscore 353.335, subject length 7446 |
| 6 | `OR031860` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | numeric spread; length 182, bitscore 353.335, subject length 7405 |
| 13 | `OR031882` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7442 |
| 15 | `MW309673` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7506 |
| 20 | `OR031905` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7475 |
| 21 | `PX501548` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7407 |
| 22 | `OR031862` | Vitivirus etavitis; domain | 98.90% / 93.70% | 1 | numeric spread; length 179, bitscore 339.459, subject length 7497 |
| 24 | `OR031863` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7475 |
| 30 | `MW309674` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7498 |
| 39 | `OR031898` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7385 |
| 43 | `MW309699` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7435 |
| 70 | `MW309694` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7497 |
| 71 | `MW309680` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7327 |
| 73 | `OQ079124` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7612 |
| 77 | `OQ079123` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7471 |
| 88 | `OR031915` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7427 |
| 98 | `OR031916` | Vitivirus etavitis; domain | 97.30% / 95.30% | 1 | numeric spread; length 182, bitscore 321.619, subject length 7489 |
| 101 | `MW309683` | Vitivirus etavitis; domain | 96.70% / 95.30% | 1 | numeric spread; length 182, bitscore 313.69, subject length 7495 |

#### SME25-218

Source: `query_013_SME25-218/report_SME25-218_2026-11-23_04_32_25.html`. SHA-256: `7b1bd0b36069ea4471b5cba28c415fed6e8847c71e5fc69ad2ebf8025b18fe1a`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `AF200841` | Drosophila simulans; none | 100.00% / 96.50% | 1 | first-hit anchor; length 682, bitscore 1352.4, subject length 14946 |
| 65 | `HM630761` | Drosophila mauritiana; none | 100.00% / 72.00% | 1 | new species; length 509, bitscore 1009.46, subject length 560 |
| 96 | `M57908` | Drosophila sechellia; none | 96.30% / 96.50% | 1 | new species; length 682, bitscore 1154.17, subject length 2528 |
| 187 | `PP145070` | Drosophila hydei; none | 94.30% / 91.40% | 1 | new species; length 646, bitscore 987.659, subject length 654 |
| 189 | `OK380915` | Drosophila melanogaster; none | 94.30% / 89.70% | 1 | new species; length 634, bitscore 971.801, subject length 635 |
| 195 | `OR732280` | Eucampsipoda madagascarensis; none | 94.30% / 79.20% | 1 | new species; length 560, bitscore 856.83, subject length 562 |
| 274 | `NC_028518` | Drosophila formosana; none | 94.10% / 96.50% | 1 | new species; length 682, bitscore 1035.23, subject length 16100 |
| 303 | `MT806963` | Drosophila sp. DKU Bio203L.S20.PC3C; none | 94.10% / 88.10% | 1 | new species; length 623, bitscore 942.067, subject length 623 |
| 318 | `OR131588` | Drosophila ananassae; none | 94.00% / 80.20% | 1 | new species; length 567, bitscore 854.847, subject length 567 |
| 321 | `KM383863` | Hetaerina titia; none | 93.90% / 93.10% | 1 | new species; length 658, bitscore 987.659, subject length 658 |
| 327 | `EU567206` | Rhopalosoma nearcticum; none | 93.80% / 91.70% | 1 | new species; length 648, bitscore 967.836, subject length 648 |
| 330 | `MG605150` | Drosophila biarmipes; none | 91.80% / 96.20% | 1 | new species; length 680, bitscore 904.404, subject length 680 |
| 331 | `KF312635` | Drosophila suzukii; none | 91.80% / 89.50% | 1 | new species; length 633, bitscore 842.954, subject length 633 |
| 368 | `MK659835` | Drosophila pandora; none | 91.30% / 96.50% | 1 | new species; length 682, bitscore 884.581, subject length 15826 |
| 370 | `LC194107` | Hirtodrosophila quadrivittata; none | 91.30% / 96.30% | 1 | new species; length 681, bitscore 882.599, subject length 685 |
| 375 | `KJ500313` | Drosophila subpulchrella; none | 91.30% / 95.60% | 1 | new species, strand; length 676, bitscore 872.688, subject length 676 |
| 462 | `JQ679121` | Drosophila erecta; none | 91.10% / 96.50% | 1 | new species; length 682, bitscore 868.723, subject length 1501 |
| 487 | `MK659841` | Drosophila serrata; none | 90.90% / 96.50% | 1 | new gaps, species; length 682, bitscore 860.794, subject length 16288 |
| 491 | `LC057191` | Drosophila pseudotakahashii; none | 90.80% / 95.80% | 1 | new species; length 677, bitscore 850.883, subject length 1451 |
| 494 | `JX887679` | Leucophenga sp. HWC-2012n; none | 90.60% / 96.50% | 1 | new species; length 682, bitscore 844.936, subject length 715 |

#### SME25-221

Source: `query_014_SME25-221/report_SME25-221_2026-11-23_04_32_25.html`. SHA-256: `ef5b7c6d425d2b1b29eb766990698228470e46decf7aa5f78eed12e5e6f146ae`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MG314115` | Eupodidae sp. BIOUG24235-D06; genus | 86.20% / 90.90% | 1 | first-hit anchor; length 621, bitscore 549.579, subject length 658 |
| 5 | `JX836859` | Eupodidae sp. BOLD:AAM8013; genus | 86.00% / 95.20% | 1 | new species; length 650, bitscore 567.419, subject length 658 |
| 7 | `JX834440` | Eupodidae sp. BOLD:ABV1856; genus | 85.90% / 81.30% | 1 | new species; length 555, bitscore 474.253, subject length 658 |
| 41 | `MN680519` | Eupodes sp. BOLD:AAF9196; none | 85.00% / 95.60% | 1 | additional missing-rank pattern; length 653, bitscore 509.934, subject length 654 |
| 43 | `MF750056` | Eupodidae sp. BIOUG19504-C10; genus | 85.00% / 85.70% | 1 | new species; length 585, bitscore 462.359, subject length 585 |
| 59 | `MF752372` | Eupodidae sp. BIOUG20090-G02; genus | 84.90% / 61.80% | 1 | new species; length 422, bitscore 329.548, subject length 426 |
| 69 | `KR099879` | Eupodidae sp. BOLD:ACL5277; genus | 84.80% / 79.50% | 1 | new species; length 543, bitscore 418.75, subject length 543 |
| 71 | `MG513057` | Eupodidae sp. BIOUG12113-A06; genus | 84.80% / 68.40% | 1 | new gaps, species; length 467, bitscore 363.246, subject length 513 |
| 100 | `KR069979` | Eupodidae sp. BOLD:ACI9912; genus | 84.50% / 90.30% | 1 | new species; length 617, bitscore 462.359, subject length 658 |
| 190 | `KR097886` | Eupodidae sp. BOLD:ACM5248; genus | 84.10% / 74.70% | 1 | new species; length 510, bitscore 369.193, subject length 540 |
| 205 | `KR070725` | Arachnida sp. BOLD:AAZ6679; order, family, genus | 84.00% / 85.10% | 1 | additional missing-rank pattern; length 581, bitscore 414.785, subject length 585 |
| 321 | `KM832352` | Eupodidae sp. BOLD:ACF9533; genus | 83.70% / 95.60% | 1 | new species; length 653, bitscore 446.501, subject length 654 |
| 340 | `KM838969` | Trombidiformes sp. BOLD:ACF7347; family, genus | 83.70% / 86.10% | 1 | additional missing-rank pattern; length 588, bitscore 404.874, subject length 589 |
| 351 | `OZ286025` | Hydrotaea similis; none | 83.70% / 83.50% | 1 | new species, strand; length 570, bitscore 385.051, subject length 20272 |
| 439 | `KR103096` | Eupodidae sp. BOLD:ACO2247; genus | 83.30% / 82.10% | 1 | new species; length 561, bitscore 367.211, subject length 561 |
| 471 | `MG508641` | Eupodidae sp. BIOUG12114-E02; genus | 83.00% / 77.30% | 1 | new species; length 528, bitscore 333.512, subject length 528 |
| 475 | `KM834051` | Eupodidae sp. BOLD:AAF9191; genus | 82.80% / 89.50% | 1 | new species; length 611, bitscore 371.175, subject length 613 |
| 494 | `MG742171` | Anopheles funestus; none | 82.60% / 82.90% | 1 | new species; length 566, bitscore 337.477, subject length 15355 |
| 496 | `MG315963` | Eupodidae sp. BIOUG24229-C09; genus | 82.50% / 95.80% | 1 | new species; length 654, bitscore 385.051, subject length 658 |
| 499 | `KR099814` | Eupodidae sp. BOLD:ACM7100; genus | 82.40% / 85.20% | 1 | new species; length 582, bitscore 337.477, subject length 582 |

#### barcode84_contig1_PE250203-B_REP1_KAPA

Source: `query_015_barcode84_contig1_PE250203-B_REP1_KAPA/report_barcode84_contig1_PE250203-B_REP1_KAPA_2026-11-23_04_32_25.html`. SHA-256: `f19b987cf0b8770133d054a998c887bc7d2d8b3dc532bb169c72087a33e0ecc5`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `GQ129020` | Euchrysops cnejus; none | 100.00% / 100.00% | 1 | first-hit anchor; length 665, bitscore 1318.7, subject length 2238 |
| 23 | `KJ402179` | Lycaenidae sp. SSG-2014a; genus | 99.80% / 89.80% | 1 | additional missing-rank pattern; length 597, bitscore 1175.97, subject length 597 |
| 40 | `MN053284` | Euchrysops osiris; none | 93.10% / 92.00% | 1 | new species; length 612, bitscore 880.617, subject length 622 |
| 44 | `MT726863` | Pseudophilotes sp. 2 AOA-2020; none | 92.40% / 92.90% | 1 | new species; length 618, bitscore 852.865, subject length 625 |
| 45 | `ON437090` | Oboronia punctata; none | 92.10% / 98.60% | 1 | new species; length 656, bitscore 888.546, subject length 656 |
| 54 | `OP712337` | Glaucopsyche laetifica; none | 91.70% / 97.60% | 1 | new species; length 649, bitscore 858.812, subject length 653 |
| 58 | `PP124922` | Iolana lessei; none | 91.70% / 95.50% | 1 | new species; length 635, bitscore 838.989, subject length 645 |
| 61 | `GQ129016` | Castalius rosimon; none | 91.60% / 100.00% | 1 | new species; length 665, bitscore 874.67, subject length 2237 |
| 85 | `JX678154` | Aricia anteros; none | 91.50% / 98.80% | 1 | new species; length 657, bitscore 858.812, subject length 657 |
| 88 | `JX093480` | Aricia vandarbani; none | 91.50% / 98.60% | 1 | new species; length 656, bitscore 856.83, subject length 2223 |
| 94 | `LT628574` | Euchrysops subpallida; none | 91.40% / 100.00% | 1 | new species; length 665, bitscore 866.741, subject length 676 |
| 98 | `FR990065` | Glaucopsyche alexis; none | 91.40% / 99.40% | 1 | new species, strand; length 661, bitscore 858.812, subject length 15228 |
| 157 | `PV033868` | Deudorix epijarbas; none | 91.40% / 96.40% | 1 | new species; length 641, bitscore 835.025, subject length 657 |
| 206 | `FJ664038` | Scolitantides orion; none | 91.30% / 98.00% | 1 | new species; length 652, bitscore 840.972, subject length 658 |
| 222 | `MK567821` | Pseudophilotes bavius; none | 91.20% / 99.40% | 1 | new species; length 661, bitscore 850.883, subject length 1474 |
| 312 | `GQ128942` | Agriades glandon; none | 91.00% / 100.00% | 1 | new species; length 665, bitscore 842.954, subject length 2238 |
| 407 | `MN140031` | Aricia cramera; none | 90.90% / 98.80% | 1 | new species; length 657, bitscore 831.06, subject length 658 |
| 414 | `MN829476` | Azanus ubaldus; none | 90.90% / 98.80% | 1 | new species; length 657, bitscore 827.096, subject length 2251 |
| 462 | `OY751454` | Phengaris arion; none | 90.80% / 99.40% | 1 | new species; length 661, bitscore 827.096, subject length 15700 |
| 494 | `PX804145` | unavailable; all | 90.70% / 100.00% | 1 | additional missing-rank pattern; length 665, bitscore 827.096, subject length 684 |

#### MG220521_3

Source: `query_016_MG220521_3/report_MG220521_3_2026-11-23_04_32_25.html`. SHA-256: `39e39addc250fab58c3b00cf995296d1bd7185467d6391926c9ce84bf5246dcf`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MG866190` | Pseudococcus longispinus; none | 97.70% / 70.00% | 1 | first-hit anchor; length 476, bitscore 856.83, subject length 689 |
| 31 | `HM474390` | Pseudococcus nr. longispinus DSPKJ168-09; none | 95.20% / 95.40% | 1 | new species; length 649, bitscore 1041.18, subject length 649 |
| 32 | `KY372505` | Pseudococcus sp. MJMB-00146; none | 95.00% / 93.50% | 1 | new species; length 636, bitscore 1007.48, subject length 636 |
| 33 | `HM474389` | Pseudococcus nr. longispinus DSPKJ169-09; none | 94.90% / 97.80% | 1 | new species; length 665, bitscore 1049.11, subject length 690 |
| 36 | `KP771957` | Delottococcus aberiae; none | 93.40% / 95.30% | 1 | new species; length 648, bitscore 948.014, subject length 648 |
| 83 | `KP692537` | Trionymus multivorus; none | 92.80% / 98.70% | 1 | new species; length 671, bitscore 949.996, subject length 671 |
| 111 | `PV056704` | Paracoccus marginatus; none | 92.70% / 86.50% | 1 | new species; length 588, bitscore 825.113, subject length 591 |
| 113 | `KY373114` | Pseudococcidae sp. MJMB-00R16; genus | 92.60% / 92.60% | 1 | additional missing-rank pattern; length 630, bitscore 876.652, subject length 638 |
| 116 | `KY372910` | Pseudococcus comstocki; none | 92.50% / 88.50% | 1 | new species; length 602, bitscore 837.007, subject length 602 |
| 119 | `KP771953` | Delottococcus confusus; none | 92.30% / 99.60% | 1 | new species; length 677, bitscore 934.138, subject length 678 |
| 187 | `MT707324` | Pseudococcus cryptus; none | 91.90% / 97.60% | 1 | new species; length 664, bitscore 888.546, subject length 664 |
| 244 | `KX015100` | Planococcus minor; none | 91.80% / 95.10% | 1 | new species, strand; length 647, bitscore 862.776, subject length 650 |
| 255 | `OP425690` | Ferrisia dasylirii; none | 91.80% / 90.10% | 1 | new species; length 613, bitscore 821.149, subject length 615 |
| 431 | `KP771955` | Paracoccus burnerae; none | 91.40% / 99.60% | 1 | new species; length 677, bitscore 886.564, subject length 678 |
| 453 | `HM474188` | Hemiptera sp. DSPKJ161-09; family, genus | 91.30% / 93.20% | 1 | additional missing-rank pattern; length 634, bitscore 821.149, subject length 638 |
| 454 | `OX465514` | Planococcus citri; none | 91.20% / 100.00% | 2 | new hsp_count, species, strand; length 680, bitscore 1745.376, subject length 30900 |
| 462 | `LC278435` | Ferrisia virgata; none | 91.10% / 97.40% | 1 | new species; length 662, bitscore 844.936, subject length 1485 |
| 478 | `KX966396` | Pseudococcus orchidicola; none | 90.90% / 95.30% | 1 | new species; length 648, bitscore 817.184, subject length 650 |
| 488 | `KP692520` | Crisicoccus matsumotoi; none | 90.60% / 98.70% | 1 | new species; length 671, bitscore 831.06, subject length 671 |
| 500 | `PP442574` | Maconellicoccus hirsutus; none | 90.20% / 100.00% | 1 | new species; length 680, bitscore 817.184, subject length 696 |

#### VE24-1351_COI

Source: `query_017_VE24-1351_COI/report_VE24-1351_COI_2026-11-23_04_32_25.html`. SHA-256: `a594af5ee65933f415ecc39c7e4eac8b8460259422abd60568ee88d0d2c206a1`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `PQ008449` | Lycoriella ingenua; none | 100.00% / 100.00% | 1 | first-hit anchor; length 660, bitscore 1308.79, subject length 672 |
| 12 | `AF319784` | Lycoriella mali; none | 100.00% / 61.50% | 1 | new species; length 406, bitscore 805.291, subject length 406 |
| 34 | `MG157231` | Lycoriella sp. BIOUG22033-E01; none | 92.90% / 77.30% | 1 | new species; length 510, bitscore 726.0, subject length 519 |
| 35 | `MG291853` | Lycoriella sp. BIOUG21999-A03; none | 92.70% / 82.60% | 1 | new species; length 545, bitscore 763.663, subject length 552 |
| 37 | `MG296988` | Lycoriella sp. BIOUG22055-D06; none | 92.30% / 86.40% | 1 | new species; length 570, bitscore 781.504, subject length 576 |
| 42 | `MT745825` | Lycoriella sp. F192; none | 91.20% / 99.70% | 1 | new species; length 658, bitscore 844.936, subject length 658 |
| 43 | `KM972210` | Sciaridae sp. BOLD:ACC2269; genus | 90.10% / 95.00% | 1 | additional missing-rank pattern; length 627, bitscore 751.77, subject length 630 |
| 51 | `KT623716` | Lycoriella sp. BOLD:ACG9235; none | 89.70% / 88.60% | 1 | new species; length 585, bitscore 688.337, subject length 588 |
| 64 | `MF847087` | Lycoriella sp. BIOUG20940-A02; none | 89.40% / 82.70% | 1 | new species; length 546, bitscore 622.923, subject length 546 |
| 71 | `KR238677` | Sciaridae sp. BOLD:ACL2692; genus | 87.30% / 78.90% | 1 | new species; length 521, bitscore 509.934, subject length 525 |
| 72 | `KR254266` | Sciaridae sp. BOLD:AAH3915; genus | 87.20% / 88.50% | 1 | new species; length 584, bitscore 563.455, subject length 591 |
| 89 | `KR770852` | Lycoriella sp. BOLD-2016; none | 86.90% / 99.70% | 1 | new species; length 658, bitscore 622.923, subject length 658 |
| 102 | `KM910312` | Sciaridae sp. BOLD:ABA6454; genus | 86.60% / 93.60% | 1 | new species; length 618, bitscore 567.419, subject length 618 |
| 126 | `MW807243` | Lycoriella sativae; none | 86.30% / 84.80% | 1 | new gaps, species; length 560, bitscore 500.022, subject length 567 |
| 159 | `KP046975` | Sciaridae sp. BOLD:ACC3902; genus | 86.00% / 96.40% | 1 | new species; length 636, bitscore 555.526, subject length 636 |
| 230 | `KR253424` | Sciaridae sp. BOLD:ACL3431; genus | 85.80% / 87.60% | 1 | new species; length 578, bitscore 496.058, subject length 582 |
| 327 | `OM596857` | Sciaridae sp.; genus | 85.60% / 99.70% | 1 | new species; length 658, bitscore 553.543, subject length 658 |
| 427 | `MG155008` | Sciaridae sp. BIOUG25595-F09; genus | 85.40% / 90.50% | 1 | new species; length 597, bitscore 496.058, subject length 597 |
| 455 | `KJ092370` | Sciaridae sp. BOLD:ABV1324; genus | 85.20% / 95.00% | 1 | new species; length 627, bitscore 505.969, subject length 627 |
| 493 | `MK861017` | Bradysia impatiens; none | 84.70% / 98.90% | 1 | new species, strand; length 653, bitscore 502.005, subject length 692 |

#### FungusB_Btub

Source: `query_018_FungusB_Btub/report_FungusB_Btub_2026-11-23_04_32_25.html`. SHA-256: `1b72d3520256246ed2d27dfc9a6f44020c182dc48c1bedb5ec6a09bb75cc505e`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `GU251879` | Neofusicoccum australe; none | 100.00% / 75.20% | 1 | first-hit anchor; length 489, bitscore 969.819, subject length 489 |
| 87 | `MT592740` | Neofusicoccum stellenboschiana; none | 99.50% / 100.00% | 1 | new species; length 650, bitscore 1265.18, subject length 660 |
| 92 | `KX505930` | Neofusicoccum cryptoaustrale; none | 99.50% / 67.80% | 1 | new species; length 441, bitscore 858.812, subject length 459 |
| 220 | `JF271781` | Neofusicoccum luteum; none | 99.30% / 62.00% | 1 | new species; length 403, bitscore 775.557, subject length 403 |
| 344 | `MT592699` | Neofusicoccum mangroviorum; none | 99.00% / 75.80% | 1 | new species; length 493, bitscore 938.102, subject length 900 |
| 359 | `MT592685` | Neofusicoccum lumnitzerae; none | 98.60% / 65.70% | 1 | new species; length 427, bitscore 799.344, subject length 433 |
| 370 | `KX505922` | Neofusicoccum vitifusiforme; none | 98.00% / 67.80% | 1 | new species; length 441, bitscore 803.309, subject length 459 |
| 373 | `KX465010` | Neofusicoccum sp. CBS 118100; none | 97.90% / 65.80% | 1 | new species; length 428, bitscore 777.539, subject length 434 |
| 374 | `MT592745` | Neofusicoccum ursorum; none | 97.80% / 100.00% | 1 | new species; length 650, bitscore 1177.96, subject length 660 |
| 387 | `GU251836` | Neofusicoccum mediterraneum; none | 97.50% / 75.20% | 1 | new species; length 489, bitscore 874.67, subject length 489 |
| 390 | `MT592724` | Neofusicoccum protearum; none | 97.50% / 68.00% | 1 | new species; length 442, bitscore 789.433, subject length 1182 |
| 401 | `MW890133` | Neofusicoccum mystacidii; none | 97.30% / 90.30% | 1 | new species; length 587, bitscore 1037.22, subject length 587 |
| 403 | `FJ238525` | Neofusicoccum parvum; none | 97.30% / 67.80% | 1 | new strand; length 441, bitscore 779.521, subject length 459 |
| 430 | `KY435929` | Neofusicoccum mangiferae; none | 97.10% / 95.40% | 1 | new species; length 620, bitscore 1084.79, subject length 646 |
| 443 | `PV221998` | Neofusicoccum sp. RB-2023b; none | 96.90% / 99.80% | 1 | new species; length 649, bitscore 1128.4, subject length 649 |
| 450 | `OP066357` | Neofusicoccum sp.; none | 96.90% / 89.40% | 1 | new species; length 581, bitscore 1009.46, subject length 1322 |
| 480 | `GU251809` | Neofusicoccum arbuti; none | 96.50% / 75.20% | 1 | new species; length 489, bitscore 835.025, subject length 489 |
| 490 | `MT592679` | Neofusicoccum batangarum; none | 96.00% / 100.00% | 1 | new species; length 650, bitscore 1082.81, subject length 660 |
| 499 | `GU251786` | Neofusicoccum ribis; none | 95.50% / 75.20% | 1 | new species; length 489, bitscore 795.38, subject length 489 |
| 500 | `MN850331` | Neofusicoccum parvum; none | 95.20% / 99.40% | 1 | new gaps, species; length 646, bitscore 1035.23, subject length 647 |

#### MP23-0432_matK

Source: `query_019_MP23-0432_matK/report_MP23-0432_matK_2026-11-23_04_32_25.html`. SHA-256: `f8b18460e1463baae31261d32cc0e934e74d736c2e82d95bc494cfe20f862cc3`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MW628970` | Xanthosoma sagittifolium; none | 100.00% / 100.00% | 1 | first-hit anchor; length 738, bitscore 1463.4, subject length 165169 |
| 2 | `DQ401357` | Xanthosoma mafaffa; none | 100.00% / 100.00% | 1 | new species; length 738, bitscore 1463.4, subject length 1462 |
| 10 | `OQ290129` | Xanthosoma robustum; none | 100.00% / 96.10% | 1 | new species; length 709, bitscore 1405.92, subject length 732 |
| 16 | `NC_051873` | Xanthosoma helleborifolium; none | 99.10% / 100.00% | 1 | new species; length 738, bitscore 1407.9, subject length 164418 |
| 19 | `JQ586657` | Xanthosoma wendlandii; none | 98.90% / 97.30% | 1 | new species; length 718, bitscore 1360.32, subject length 778 |
| 23 | `AM920611` | Syngonium auritum; none | 98.40% / 100.00% | 1 | new species; length 738, bitscore 1368.25, subject length 1753 |
| 36 | `NC_068801` | Caladium lindenii; none | 98.20% / 100.00% | 1 | new species; length 738, bitscore 1360.32, subject length 168888 |
| 38 | `AM920618` | Zomicarpella amazonica; none | 98.20% / 98.50% | 1 | new species; length 727, bitscore 1338.52, subject length 1761 |
| 39 | `KX783790` | Syngonium podophyllum; none | 98.20% / 96.70% | 1 | new species; length 714, bitscore 1312.75, subject length 779 |
| 56 | `KU523413` | Amorphophallus angulatus; none | 97.50% / 92.40% | 1 | new species; length 682, bitscore 1217.6, subject length 689 |
| 81 | `AF387408` | Amorphophallus napalensis; none | 97.30% / 99.60% | 1 | new species; length 735, bitscore 1298.87, subject length 1733 |
| 82 | `PZ226531` | unavailable; all | 97.30% / 99.60% | 1 | additional missing-rank pattern; length 735, bitscore 1298.87, subject length 152492 |
| 109 | `KU523427` | Amorphophallus cicatricifer; none | 97.20% / 95.30% | 1 | new species; length 703, bitscore 1239.41, subject length 741 |
| 159 | `MH551903` | Peltandra virginica; none | 97.00% / 98.50% | 1 | new species; length 727, bitscore 1267.16, subject length 753 |
| 265 | `EU886588` | Protarum sechellarum; none | 96.60% / 100.00% | 1 | new species; length 738, bitscore 1263.19, subject length 2435 |
| 270 | `PX683778` | Amorphophallus ochroleucus; none | 96.60% / 99.60% | 1 | new species; length 735, bitscore 1259.23, subject length 172779 |
| 281 | `MH332517` | Amorphophallus paeoniifolius; none | 96.60% / 96.50% | 1 | new species; length 712, bitscore 1221.57, subject length 780 |
| 311 | `MW035336` | Amorphophallus commutatus; none | 96.30% / 97.70% | 1 | new gaps, species, strand; length 721, bitscore 1215.62, subject length 738 |
| 461 | `JQ238825` | Alocasia culionensis; none | 95.90% / 99.60% | 1 | new species; length 735, bitscore 1219.58, subject length 2418 |
| 472 | `PV231679` | Arisaema thunbergii; none | 95.80% / 100.00% | 1 | new species; length 738, bitscore 1217.6, subject length 173154 |

#### 512503_1_Andrew

Source: `query_020_512503_1_Andrew/report_512503_1_Andrew_2026-11-23_04_32_25.html`. SHA-256: `66a3e748e36373609ec39e40354e5cfcdab0a21d001783f660151a72c4065461`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `KP117235` | Bulimulus aff. sporadicus ASHB-2015; none | 98.60% / 100.00% | 1 | first-hit anchor; length 653, bitscore 1223.55, subject length 654 |
| 8 | `OP459706` | Coleoptera sp.; family, genus | 92.20% / 17.80% | 1 | additional missing-rank pattern; length 116, bitscore 159.073, subject length 318 |
| 17 | `MG120203` | Agromyzidae sp. BIOUG23528-B03; genus | 91.20% / 19.10% | 1 | additional missing-rank pattern; length 125, bitscore 161.055, subject length 658 |
| 72 | `OZ219097` | Leptotes pirithous; none | 91.00% / 18.70% | 1 | new species, strand; length 122, bitscore 155.109, subject length 15408 |
| 181 | `MW059094` | Poecilosclerida sp. 5 JV-2020; family, genus | 88.50% / 23.90% | 1 | new species; length 156, bitscore 167.002, subject length 1122 |
| 203 | `EU512135` | Glossodoris sp. 7 SU-2008; none | 85.70% / 28.90% | 1 | new species; length 189, bitscore 161.055, subject length 588 |
| 204 | `MN241305` | Otala xanthodon; none | 84.30% / 38.90% | 1 | new species; length 254, bitscore 186.825, subject length 660 |
| 214 | `PP920074` | unavailable; all | 83.30% / 99.20% | 1 | additional missing-rank pattern; length 648, bitscore 428.661, subject length 668 |
| 219 | `LN515537` | Stagnicola montenegrinus; order | 83.10% / 44.40% | 1 | additional missing-rank pattern; length 290, bitscore 186.825, subject length 626 |
| 230 | `MT357166` | Haploptychius sp. 2 TS-2020; none | 82.30% / 84.80% | 1 | new species; length 554, bitscore 321.619, subject length 657 |
| 250 | `AF199086` | Gyraulus chinensis; order | 82.20% / 53.60% | 1 | new species; length 350, bitscore 194.754, subject length 579 |
| 273 | `PV176515` | Parmarion martensi; none | 82.00% / 78.90% | 1 | new species; length 515, bitscore 283.956, subject length 601 |
| 274 | `MW532815` | Anguispira nimapuna; none | 82.00% / 68.80% | 1 | new species; length 449, bitscore 248.275, subject length 449 |
| 320 | `MK858439` | Cryptozona siamensis; none | 81.60% / 91.70% | 1 | new species; length 599, bitscore 307.743, subject length 602 |
| 388 | `MG421953` | Mediappendix sp. BIOUG27664-D10; none | 80.70% / 73.50% | 1 | new species; length 480, bitscore 214.576, subject length 577 |
| 394 | `KY904741` | Succinea sp. voucher 2279; none | 80.50% / 100.00% | 1 | new species; length 653, bitscore 279.991, subject length 667 |
| 429 | `KT602776` | Poeycoptis lituus; none | 80.10% / 85.60% | 1 | new species; length 559, bitscore 228.452, subject length 1256 |
| 449 | `NC_026043` | Gastrocopta cristata; none | 79.80% / 100.00% | 1 | new gaps, species; length 653, bitscore 240.346, subject length 14060 |
| 458 | `OR661217` | Acusta redfieldi; none | 79.50% / 78.70% | 1 | new species; length 514, bitscore 178.896, subject length 517 |
| 499 | `MN807147` | Platevindex luteus; none | 78.40% / 96.50% | 1 | new species; length 630, bitscore 170.967, subject length 630 |
