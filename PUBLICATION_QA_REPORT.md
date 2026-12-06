# Current publication QA status

**Release decision: NOT_READY.** Automated build and render evidence do not imply
scientific verification, rights clearance, or human visual approval.

- Generated UTC: `2026-12-06T05:14:20+00:00`
- Branch: `copilot/refresh-visual-qa-reports`
- Source commit: `8369fd96e741b72807fb97d2a35af66fc6715997`
- Worktree dirty when generated: `True`
- Inventory ID: `427797435f1b2f978a6ec6a508a71d08b6999e20b495e9054dfa155c8e32be69`
- Authoritative inventory: `reports/REPOSITORY_INVENTORY.json`

## Current scope and gates

| Gate | Current evidence | Status |
|---|---|---|
| Plant registry | 137 records; 0 profiles and 0 taxonomies verified | BLOCKED |
| Calendar | 359 source entries; 0 verified, 0 corrected, 359 unresolved; 0 reviewed; 0 approved for publication; 0 audit errors | BLOCKED |
| Botanical artwork | 137 candidates; 0 approved | BLOCKED |
| Educational figures | 57 figures; 0 approved | BLOCKED |
| Historical-image rights | 70 records; 0 approved | BLOCKED |
| PDF rendering and inspection | 2621 pages across 11 PDFs; 2621 hash-verified renders; 0 human-inspected; 0 approved; 585 AI-screened, 0 AI flags, 2036 not AI-screened | BLOCKED |

Calendar status counts are recorded as follows:

- Decisions: `{"UNRESOLVED": 359}`
- Reviewer status: `{"PENDING": 359}`
- Publication status: `{"WITHHELD_UNVERIFIED": 359}`
- Plant identity: `{"CANDIDATE_UNVERIFIED": 73, "GROUPED_UNRESOLVED": 158, "UNRESOLVED": 128}`

## Publication files

| PDF | Role | Pages | SHA-256 |
|---|---|---:|---|
| `publications/components/Errington_Gardening_Encyclopedia.pdf` | component | 335 | `ee2ec581093d5be1fada230ecc097c80996c79c2cadbcc79bccf32152817814a` |
| `publications/components/Errington_Monthly_Gardening_Guide.pdf` | component | 44 | `e7b28eaa8cb5263db06da37908dcb3e1abdde5fc41c0fb0b62ca24b0e5c6a27c` |
| `publications/components/Errington_Illustrated_Plant_Directory.pdf` | component | 293 | `c8bdb5181eee47391b85241829830fbe9f303529930996f74da8479bc47b3676` |
| `publications/components/Errington_Botanical_Illustration_Collection.pdf` | component | 277 | `d526e11521d68404f844e3d5c3189adda892d6701b85d686c52a49ae1390dfed` |
| `publications/components/Errington_Educational_Figure_Collection.pdf` | component | 60 | `c901e7ec18126252fe685756f51af5fbb0911e2494def6cb79ba293129678891` |
| `Errington_Complete_Gardening_Handbook.pdf` | primary reader edition | 1011 | `fd464fc198ec3812dd0dba5f123576301791fed387dde39f85c07a5fbc48ee96` |
| `publications/review/Errington_Educational_Figure_Review.pdf` | internal review artifact | 60 | `6d0a539a4272394b3240f21f61f02b82e7636e4d5635911d8cb8ec7097e263b1` |
| `Errington BC Zone 8a Planting Calendar.pdf` | historical source document; not a current recommendation | 89 | `12c570c5f225fa9dcfeba3af7f9b01a655acf86961341a58e8b89778d9860ca7` |
| `publications/review/Errington_Image_Review_Checklist.pdf` | internal review artifact | 174 | `0c708b210931f0e20d0cf4742e7c9eb37f18783e92492fe4c8d0a010fbbe20e0` |
| `publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf` | legacy/alternate publication; current publication status unresolved | 261 | `35aa5f9e536f0751da9850dce0e276f5c5205252627fbfe9109ebaf36acc23d9` |
| `reports/historical_review/CONTACT_SHEET.pdf` | internal review artifact | 17 | `0798f2f6a09156c9dda4c834831acb7250e29c54467acf61d82366a595dc747d` |

## Source and verification provenance

The following protected source and implementation inputs are hashed in the
machine-readable inventory:

- `SOURCE_SHA256SUMS.txt` — SHA-256 `4ad0ce46ac99e02b8c577047ef503329da5c27b1516b7b66e37f2e4247ed8da3`
- `build_all.py` — SHA-256 `128c02bdab3153f073cea30c183da2f4f2c71ac03988498d080a042e7df63cad`
- `calendar_review.csv` — SHA-256 `5ce37fcbf19d254ab3b7af30c213bd4be11a69ec1ffe1216709ca7bf7b2ab29e`
- `claims/CLAIM_SOURCES.csv` — SHA-256 `860dc1349afa016ea48c960142bfad1a8fd7370abe54ff74c5c10e010859c0b8`
- `data/local_climate_evidence.json` — SHA-256 `f7d1ad501543b9d88ebf6385149ce43add521c1b016c677f55c416f7b92ff1c1`
- `educational_figures/FIG-001-plant-anatomy.png` — SHA-256 `dad763b8bb8f191c3e4c3deb958bbce17402399c79af85eff240746c0646b477`
- `educational_figures/FIG-002-root-comparison.png` — SHA-256 `6b6dc102224429a3bc5aa88ef26ea1e52509b0dba549d3ce38cc1c585a86dd65`
- `educational_figures/FIG-003-leaf-arrangements.png` — SHA-256 `930f5690c11cfd8598f8ba5d38472d48e9b9d438b335b674d5f212f84eab4d26`
- `educational_figures/FIG-004-flower-anatomy.png` — SHA-256 `ad5ec4a137c6f0426be0b3a0b7fafba01edd5e1be9c4b626acddc6a16062729a`
- `educational_figures/FIG-005-pollination.png` — SHA-256 `c13c9283e230d957cd0091c2785fef207adb07a383b91bf6010178b3460a75f1`
- `educational_figures/FIG-006-seed-development.png` — SHA-256 `134f49f7e9511873213dabacfcb269867ba63c8e36f3863ed19eae3ae3a92d67`
- `educational_figures/FIG-007-storage-organs.png` — SHA-256 `fc2985fcd07de1730da2d5139693d3f93fd9edca225f1f2377d21b1f1dac217c`
- `educational_figures/FIG-008-monocot-dicot.png` — SHA-256 `6db6c061737d9e3005fde65d1c1930e644fba12ed082a135b4282cf9a1fdc9c3`
- `educational_figures/FIG-009-fern-reproduction.png` — SHA-256 `d1360dce44c380a6b3df2a505c94bedfe63cb3794ccea219186286f8bb464b44`
- `educational_figures/FIG-010-soil-horizons.png` — SHA-256 `2f0b20edb966ae7844434a8cd9a428b82c339511b7553e440cde51ecdbb7bd24`
- `educational_figures/FIG-011-soil-texture.png` — SHA-256 `7d0ab99f41f70719d01c44bb16d4d1f2e72406ea8c975dcf1b6934abe80db527`
- `educational_figures/FIG-012-drainage.png` — SHA-256 `0f4c94acf1f193d7ecdc5e3694b31f9555dffb1bc3554f698467d2cb1cc440dd`
- `educational_figures/FIG-013-compost.png` — SHA-256 `349cf6b23b57356dead04a47e02066175a907e97effef6261bf7b59870925656`
- `educational_figures/FIG-014-mulching.png` — SHA-256 `31a0c6f0bd272ed13e9edafaa11e0ae949ce452d463c5a9f7edba578f13d6f72`
- `educational_figures/FIG-015-raised-bed.png` — SHA-256 `2d99026070257ee9f9a8acc8200283c13f9f3f6fe5f4f63bcfd04d9936bb76d3`
- `educational_figures/FIG-016-root-moisture.png` — SHA-256 `3bb10996464f53f02e89b1b8a0e68a1d830c3d6964ea6c2fdd41836275d82ad8`
- `educational_figures/FIG-017-seed-germination.png` — SHA-256 `23094e4712dc15ae10b1c2717b6561ef202d895fe1e0a136290690574393364e`
- `educational_figures/FIG-018-indoor-starting.png` — SHA-256 `b7a18a1cb5641f388363cc69d563e57379ebb6664ebfaf344abd3c306a071755`
- `educational_figures/FIG-019-hardening-off.png` — SHA-256 `c14759a18ede4f1931e98d3017bfba920ee9728810ba2b7df29f914d53813aac`
- `educational_figures/FIG-020-transplanting.png` — SHA-256 `8c20cf3670be687ae1640166e4033cdf1bd71a57a0085d3fb736f288cfd88fef`
- `educational_figures/FIG-021-stem-cuttings.png` — SHA-256 `1a7b20e4c25dc072ff5fc04a4c2ba8e667fdc42601d25cbf1cbc841464f3acd9`
- `educational_figures/FIG-022-division.png` — SHA-256 `f7c2e122e5ac279cecf7a30a020b73c5cf8dcdd456a2d0703f003c0c37b07a4e`
- `educational_figures/FIG-023-raised-layout.png` — SHA-256 `5e0bc67d03e6e95e3be6c679cbf844f17f873d00a21b848c0cfabece7c594ffb`
- `educational_figures/FIG-024-spacing.png` — SHA-256 `c4468bd3bdeb694dcc3fb7e6b7bbec82a081e60aa692958f0dbee67b31d0a11e`
- `educational_figures/FIG-025-succession.png` — SHA-256 `974c2f9dabfcbe4291002554ec8b8e640bba09fe41fcaa3aee3e5f52af30b469`
- `educational_figures/FIG-026-rotation.png` — SHA-256 `c528a8a4a817dfe5c2d2a452392bf36e5c3b7fdd3fecac6ec682027d1b794f36`
- `educational_figures/FIG-027-companion.png` — SHA-256 `374555dba538976915d2a0cca83d674fa7480718b7dd2bd7ed4838a687eebad1`
- `educational_figures/FIG-028-container.png` — SHA-256 `a88793903ead873e7d092124309d493c1fc8d11ea194ae3f790c1e43ca3692f4`
- `educational_figures/FIG-029-vertical.png` — SHA-256 `49b92a35807b29f71a341f9e9f31821e8e9901e31e225e659e9c3facdd9fb10c`
- `educational_figures/FIG-030-beneficial-insects.png` — SHA-256 `02ddd0fe48f704632274a50c79d85e5fa29c94ffe0e43c582152ce05b267491d`
- `educational_figures/FIG-031-ipm.png` — SHA-256 `ddbccf117ead40e77a95aa0d850bbff71394b5395adb01ba6dab3b605f485c95`
- `educational_figures/FIG-032-diagnostic.png` — SHA-256 `f3b6d12b0249319dc221a29a383056c809217537d4df8abb47825e5335cc9081`
- `educational_figures/FIG-033-annual-cycle.png` — SHA-256 `608477ee0b0d2112152f237fb303d4b0882503e8506525d28c329391e84752a5`
- `educational_figures/FIG-034-frost-protection.png` — SHA-256 `155c6ed5e94600d281939d29bb0fc7167aba13d0965bab29163c498b0221e8f1`
- `educational_figures/FIG-035-harvest-maturity.png` — SHA-256 `4064b697d63a6036a233b88a00a839796ed47c5fa1cf200ae5d60d5c90a84731`
- `educational_figures/FIG-036-native-pollinator.png` — SHA-256 `dd50fb810cf2733ea210593c5bbbcb4ee8ae400537db4df71cbb9bc8d60277b6`
- `educational_figures/FIG-037-frost-pocket.png` — SHA-256 `744e4714f3a27f3e7d077e8008cd7d7a778696dc2015bdfba412d42e57b72338`
- `educational_figures/FIG-038-microclimate-map.png` — SHA-256 `0ec2f9005bbba842aeac652c5ef79a21c30bb3f3b8d39ecf27eeb6fc967fefdc`
- `educational_figures/FIG-039-garden-access-layout.png` — SHA-256 `a1c403e3bf82231c8605b0cd5e821a98cf59efb222e21bc6bbbef84355d86f04`
- `educational_figures/FIG-040-soil-workability-check.png` — SHA-256 `422f1e26b49a71483038a7262f1374499bb74f45ad5ae7f720760a582999e47a`
- `educational_figures/FIG-041-compaction-roots.png` — SHA-256 `1984ecf29207c7755b6fb460b20f2e46973fb5f6b6585bcce4b6bd3025b9af5a`
- `educational_figures/FIG-042-root-zone-moisture-check.png` — SHA-256 `ea9e918acb067e4b703a0fe956435ffd4a422d22ab3ebbfbec305e42c6f2be29`
- `educational_figures/FIG-043-seedling-light-comparison.png` — SHA-256 `54056e668f7fa48a123ad749cf8a7ea25f4071c5217bf14fbf3e53c7905956cc`
- `educational_figures/FIG-044-seed-tray-record.png` — SHA-256 `6fa294185297ec49345d9ee153f75fa8056773fa1b8ff00f58c5bc53ff916da0`
- `educational_figures/FIG-045-transplant-sequence.png` — SHA-256 `3dbcf84c8a711f06b70cdbb770f20e7c6c1249c6eda1d3ab1d6e40ddde2e761d`
- `educational_figures/FIG-046-root-watering-check.png` — SHA-256 `747547aa6a03198ddd7be39b67fa2986e01428e5e6dddf181ba0c7544afd97e4`
- `educational_figures/FIG-047-container-drainage.png` — SHA-256 `1f1e1d0c3802df87de5f66de35950c9019ae41584c205c707bfedbbf39ddb2e6`
- `educational_figures/FIG-048-succession-bed-map.png` — SHA-256 `92ae541d922e50e9d29dc636e2f4135dad8fc70ba3f361e1ff6ab16a7ef41bcd`
- `educational_figures/FIG-049-crop-rotation-record.png` — SHA-256 `ab9dc3919b536dc0d721a53c9f7576550862d66e74657f15bea9272c78ab8687`
- `educational_figures/FIG-050-compost-troubleshooting.png` — SHA-256 `2b510be78ce992a6bc99223b983c8986f828b6a1b178907fcd6bc776ca93d575`
- `educational_figures/FIG-051-pest-observation-record.png` — SHA-256 `c500df1a57ced97e12ffd8842c2e8162850cceb4224175c033fa4696badeb818`
- `educational_figures/FIG-052-ipm-response.png` — SHA-256 `8d3026b6f039db9fe1f905386383cca2c7f60bed41ef7843422988ebbac1e399`
- `educational_figures/FIG-053-irrigation-check.png` — SHA-256 `bf205a2dff36bf9bde8389b0b1f76a521af1de22e9109417ca1d104dfd421f8a`
- `educational_figures/FIG-054-pollinator-nesting.png` — SHA-256 `d0facb5c31442098b825e95329a46ea0ab14f0999b0469174c72b735de647d67`
- `educational_figures/FIG-055-harvest-cue-checklist.png` — SHA-256 `6055f7df6615fc8d7468c453e4a7a00b4c86176742a6c2b8c42c1d8343e79ba1`
- `educational_figures/FIG-056-seasonal-garden-ledger.png` — SHA-256 `81836e6768a164de964170e48e2a961d904be4c6e9571f21bda81199841cf1b8`
- `educational_figures/FIG-057-tool-cleaning-propagation.png` — SHA-256 `55d0b3aacb149dbd2443db61002c3991e299a67b7d5a38f39af9a0e0bec2946d`
- `educational_figures/figure_manifest.csv` — SHA-256 `3ee32c0742f432b5601145a75da7912385cc892039b455184c15718221e9befa`
- `errington_calendar_entries.csv` — SHA-256 `27088264f5f16905a164fdb14495bfe37134d57ce139b0f3bf09eadf6a5aa8aa`
- `generate_release_status.py` — SHA-256 `153daf292dc53adf5e2e9f5ffb5440c318cc74d3efd17df234a2c69fecb4dec2`
- `plant_illustrations/concept_candidates/ALLIUM.png` — SHA-256 `d9d6e27d3a76e219a5b957b766e3cbb30acbad449acfbc393751d2cd0ca0ef14`
- `plant_illustrations/concept_candidates/AMMI_MAJUS.png` — SHA-256 `2bfbe97b27cbea32a4a6b78d90ee19361fb570f8e102f571c66de7cddf9973c6`
- `plant_illustrations/concept_candidates/ANEMONE.png` — SHA-256 `f7fdb1ae957886c6a7a61039e1d8d09864fdd694e4734ae29e1da3990ce9f66d`
- `plant_illustrations/concept_candidates/ANTIRRHINUM.png` — SHA-256 `71d06d3b9d88433a2b28e5ad866a6b3fef189e9841ab66fb1428fa2a4763628e`
- `plant_illustrations/concept_candidates/APPLE.png` — SHA-256 `85185e6472d4338769ad424cfe075f664a2a17f4aa98f7dee3e4f79e0e151ec4`
- `plant_illustrations/concept_candidates/ARUGULA.png` — SHA-256 `a3e992fda6fd0c06c4e4f9d4b5ca6fc3c02fa77a029e4d09fbe054ebd03f0850`
- `plant_illustrations/concept_candidates/ASPARAGUS.png` — SHA-256 `0f21c5f2f7b991b8b687d7720645a1dd15958519b85ac945c797d9b03cb61972`
- `plant_illustrations/concept_candidates/ASTERS.png` — SHA-256 `746977b41fb0cbfc069c2f01f340eb40bdcecf5479c1cc43e7808d68f6e68bfb`
- `plant_illustrations/concept_candidates/ASTILBE.png` — SHA-256 `845b012f6950d5280541f8b7ba55820670c1caca03393b50ec73b3a4c498434c`
- `plant_illustrations/concept_candidates/AUBRETIA.png` — SHA-256 `07ec56822d4025cf00651bd1020c59ee189a87993c8c4b3243709d697152064d`
- `plant_illustrations/concept_candidates/AZALEA.png` — SHA-256 `e2591d01942c86e120d4bb806386a0f57da1cad654e747d4023dfdb6c24dd2d9`
- `plant_illustrations/concept_candidates/BASIL.png` — SHA-256 `61fa553e18b77e4c29452366d58c77ffa198de90053219f522e167fa4907e8bf`
- `plant_illustrations/concept_candidates/BEANS.png` — SHA-256 `0e4c6c8ffdaf6ceb40ee8413513f7aa64f0b3544015f3281e008c5d6c65038ab`
- `plant_illustrations/concept_candidates/BEETS.png` — SHA-256 `992fc7346d50f74f90230c30535e7a3cfc2f8c8b22c97fbd91e37d1a6278487c`
- `plant_illustrations/concept_candidates/BELL_PEPPER.png` — SHA-256 `ab28dab381f23236398061bbc3af71e5a9886815de8c2b932361259262d1492c`
- `plant_illustrations/concept_candidates/BLEEDING_HEART.png` — SHA-256 `6d7ee23a2ecc41ce63b7a0d8145946204dded85623314abe09069c1fb3d4f9f7`
- `plant_illustrations/concept_candidates/BLUEBERRIES.png` — SHA-256 `74961a4fb95edc5d28526fa345c23f109def463c9f96723b3342765130d571ac`
- `plant_illustrations/concept_candidates/BORAGE.png` — SHA-256 `100a8a6c90eb7c39075fc879fe655ba5300d7503c50da2d0858cf3a60a40fff4`
- `plant_illustrations/concept_candidates/BROCCOLI.png` — SHA-256 `b249af70a95a9280bb6d20eaf30060c09da85788721cc99078aef9df06bb462b`
- `plant_illustrations/concept_candidates/BRUSSELS_SPROUTS.png` — SHA-256 `612fcb4bc40695c99d1aab616f401ed567bb5d7b732cbd0872455f990bc75f31`
- `plant_illustrations/concept_candidates/BUDDLEJA.png` — SHA-256 `f06f334b357bf31ef189ade696095c7cc7b8f54f148ea069f7426378419b70c3`
- `plant_illustrations/concept_candidates/CABBAGE.png` — SHA-256 `f079bea93a279228dfc3e87fae1c93731d372c5a3a195edebdb2ebe2651458d7`
- `plant_illustrations/concept_candidates/CALENDULA.png` — SHA-256 `2a564fd1782d8f61ac8ca23428ed0e7f579500c0af376d0144bb54fdd59475e8`
- `plant_illustrations/concept_candidates/CAMAS.png` — SHA-256 `2bda00a10c89874cf364b684b8397f374ee2d3978286b4e870050b44719ec49c`
- `plant_illustrations/concept_candidates/CAMASSIA.png` — SHA-256 `fb36d1528fb59a5b384a4058a24b515be6695096e51be89dd163815f40aaa01a`
- `plant_illustrations/concept_candidates/CAMELLIA.png` — SHA-256 `a74bd9e70e6d9261c4f90432724027d41e6bb1bceaa10ea63fc8472158f2dc58`
- `plant_illustrations/concept_candidates/CANTALOUPE.png` — SHA-256 `2763d705f8804de0ea7d5e44a9262096942c94b5fecd0e249d4d4f2c4c321b41`
- `plant_illustrations/concept_candidates/CARROTS.png` — SHA-256 `b37e66f76eae7ef8dfd3667e80bfa6e6e7802adcc5e027568c33e2fd720410a9`
- `plant_illustrations/concept_candidates/CAULIFLOWER.png` — SHA-256 `00d0133a6014a4ebbed66ae69c911be7b0d90de4047138edab8dd2ab770318a2`
- `plant_illustrations/concept_candidates/CELERY.png` — SHA-256 `94591e13067e29b41d8c4d3ff3420c1c92192d3bbfed2e8fd66946eb7f3a1b09`
- `plant_illustrations/concept_candidates/CELOSIA.png` — SHA-256 `5ec7f9551f2d5207cd16c50211880ae7e744e61eb9524791f74c47a90d61dbd0`
- `plant_illustrations/concept_candidates/CHERRY.png` — SHA-256 `5fd6b5bbba89396a765d39f8f240075f8e967184860f059e1728ad0ff785f621`
- `plant_illustrations/concept_candidates/CHERVIL.png` — SHA-256 `db86791f014b89546d33c67acf9a5831f6c4fc6753ed148a8da400553bed81a3`
- `plant_illustrations/concept_candidates/CHIVES.png` — SHA-256 `20c699833c934585e78560e38be43592673c1d0af207bcd0209a026d631c90eb`
- `plant_illustrations/concept_candidates/CILANTRO.png` — SHA-256 `b7ecb753acfc18a58b8aa3a58559438bdefa689c3f3d212a45b671c8433727f6`
- `plant_illustrations/concept_candidates/CLEMATIS_GROUP_3.png` — SHA-256 `5a10330570298fc4974807cd4a0bc8dbf9384048fe0c82509ebaea46897d3088`
- `plant_illustrations/concept_candidates/CLEMATIS_MONTANA.png` — SHA-256 `8674d4015ae151457e05b61f8e9261f85e907ec77c6635987574b04f3732a566`
- `plant_illustrations/concept_candidates/CLEOME.png` — SHA-256 `f7d0da8bca6729cd63fb63c6670f69fa062a5847341ae8451a12c580eb829f21`
- `plant_illustrations/concept_candidates/CORN.png` — SHA-256 `8333b79abbe451cc2059c4346c95dcc4428b6bb16283d5bda4781f153ad25bd2`
- `plant_illustrations/concept_candidates/CORNFLOWER.png` — SHA-256 `658405f8a03afe56577ad9a8067bb7908b96c1e611e522c841c613164d95a43e`
- `plant_illustrations/concept_candidates/COSMOS.png` — SHA-256 `e2f40571ad20d7c92c2bd1956d8def4168584e898cfffda81972fb9759903829`
- `plant_illustrations/concept_candidates/CROCUS.png` — SHA-256 `fd9ff8548c35354195992ceeb61a0cd73afbcbf94cef703dabcae5089b7512f0`
- `plant_illustrations/concept_candidates/CUCUMBER.png` — SHA-256 `fe52f3146093dfb059268eb506aafe7e2f522a628106c85d59135b38ea09dc67`
- `plant_illustrations/concept_candidates/CURRANTS.png` — SHA-256 `6b7fa08ad6962fca63c30ebd6262ce0979ab6ae7cdc8e8398ec969d274dd7e20`
- `plant_illustrations/concept_candidates/DAFFODIL.png` — SHA-256 `2158ff50a65108f8e776415b5b2723f7fa6dfd89d9ac400ede82ee6df11d3848`
- `plant_illustrations/concept_candidates/DAHLIA.png` — SHA-256 `43c6bd2f926eab0c0e60406e208b4b7179ca8de9e09741c6f8645a122348982c`
- `plant_illustrations/concept_candidates/DAYLILY.png` — SHA-256 `66187ddd4ad3410f5cfa3a44645296c2cc5e7de7e2acd913efd7293b11b56dc5`
- `plant_illustrations/concept_candidates/DELPHINIUM.png` — SHA-256 `6c5d71addab020b60db7fdb088fa5ab806e3b23cbe5351d742022563a7e7abcd`
- `plant_illustrations/concept_candidates/DEUTZIA.png` — SHA-256 `a75f3b648594313bde9c508434231b9a04a2e8f7678d90aa8227b4f972092c5a`
- `plant_illustrations/concept_candidates/DILL.png` — SHA-256 `4f967c40f77c742bb820a002b8855b1f09f6cacb08a14966cf9890c08c5f5ada`
- `plant_illustrations/concept_candidates/ECHINACEA.png` — SHA-256 `73dd581613b35506d6b10a4462c229b1d0eb14abebd29300f973fbe42ca62499`
- `plant_illustrations/concept_candidates/EGGPLANT.png` — SHA-256 `8af13c463806adaab2630ac120f05857ed5bec7abf3600c0bc0b1470658644ee`
- `plant_illustrations/concept_candidates/FENNEL.png` — SHA-256 `a4bac15223e8a1226319e404cbbbe040d1e699b2290a8c9ba5438b9918a897f6`
- `plant_illustrations/concept_candidates/FERNS.png` — SHA-256 `d094e018e8da3bad72af112cb1959f205fb6d0b02d551e76f7ea930a421e3e1b`
- `plant_illustrations/concept_candidates/FORSYTHIA.png` — SHA-256 `f7bb3125b0f45dca39729627ce0da46e3bfbede8f22fc8dff1d459c6ee9e021e`
- `plant_illustrations/concept_candidates/GAILLARDIA.png` — SHA-256 `93fe6b43f642cb5cfcbbc11f370087c1feec79be1dd2873e8dd1bbeaee5ae3da`
- `plant_illustrations/concept_candidates/GARLIC.png` — SHA-256 `9c658014fd57a39369252bf86857d7c9f94edda76741c360a183e9572ae53fcf`
- `plant_illustrations/concept_candidates/GARRY_OAK.png` — SHA-256 `6c2633ae386bb40068aef580894e94358f771045e5ff6c6daab432704b6d1ce2`
- `plant_illustrations/concept_candidates/GLADIOLUS.png` — SHA-256 `503152fde6ba5db76cf375c2d9984188bfc2b61ca30c03f9024892d24cdd5060`
- `plant_illustrations/concept_candidates/GLOBE_ARTICHOKE.png` — SHA-256 `2d9b3d1ba81e9cb06e698dd9b4a8ecfde86d7eb4e0bd545fe93026dcdd604529`
- `plant_illustrations/concept_candidates/GOOSEBERRIES.png` — SHA-256 `0a0cddb87a64f2ddae5779dc1d99de844e685b964ac1247fedb79670901733be`
- `plant_illustrations/concept_candidates/GRAPES.png` — SHA-256 `efee7ae3849bdae534078777c09c606085f6429e1bb4a0e80037b2f2d93ce534`
- `plant_illustrations/concept_candidates/HELLEBORES.png` — SHA-256 `72552ab27b2504fb942c1be7ae97926eb2eac3fd439f7b39b10731ad7fef49cb`
- `plant_illustrations/concept_candidates/HEUCHERA.png` — SHA-256 `bcaae911289aef06fc17653308790e80a6d250a57dd034d0b3123b16d8a79edd`
- `plant_illustrations/concept_candidates/HONEYSUCKLE.png` — SHA-256 `77c05105774fe6602e13351e6c98ab3f16971785546a2d5cada99e38491776cf`
- `plant_illustrations/concept_candidates/HOSTAS.png` — SHA-256 `ecbb842c37c1da1356da131a275c6b19db38338dd7927b00bd7b643870a36ddd`
- `plant_illustrations/concept_candidates/HYACINTH.png` — SHA-256 `e476575f09d69a887d6085697ca50538e5a5d3741682ee1a213c91c3c2ab0855`
- `plant_illustrations/concept_candidates/HYACINTHS.png` — SHA-256 `197b1ad52e2c26142757384bdc2cc8d218916e33b8923767c176943395081f59`
- `plant_illustrations/concept_candidates/HYDRANGEA_PANICULATA.png` — SHA-256 `5481e8928faa8e13b6824f5e8719aae56cc49131026d72f25aecc310e9ad26cf`
- `plant_illustrations/concept_candidates/IBERIS.png` — SHA-256 `59e1a6441feb460a78ffa24eca1ede9c4209bfe2dd387a8396ba31168e659f8f`
- `plant_illustrations/concept_candidates/IMPATIENS.png` — SHA-256 `20b536e9e22f43ff394ff77056091bc87845d9ee49f97f54cb850628e3928da2`
- `plant_illustrations/concept_candidates/IRIS.png` — SHA-256 `3474b906b37aab8714e8c03ed03c826adf919434ea3526350eb11d6393c151f5`
- `plant_illustrations/concept_candidates/KERRIA.png` — SHA-256 `c60ecce8215ac89e5764a6c4ed71402bf9b2997bd5782c0727be58625711b544`
- `plant_illustrations/concept_candidates/KOHLRABI.png` — SHA-256 `ceb565fc730f7278698e3e09acf98d6bb6b67db9d2a98e1a86841a7909fd44e3`
- `plant_illustrations/concept_candidates/LARKSPUR.png` — SHA-256 `b369afb2a8132a5b98e9b2d51a12c9a9877b0e8a84b96212f51d0a56a11eb2a8`
- `plant_illustrations/concept_candidates/LAVENDER.png` — SHA-256 `cfb5ede26ada3215a5fb5caa452631151dde2eccfb12d7dbbce406bb95fcbd9e`
- `plant_illustrations/concept_candidates/LEEKS.png` — SHA-256 `66e08948773cc3cb5d59133734b643b1d6ce15f4256c54bf20a6848dedffdbf0`
- `plant_illustrations/concept_candidates/LETTUCE.png` — SHA-256 `789327068f76f98d25156ed2fce55ceff5eb9f67a9f9f006e51915f67c116756`
- `plant_illustrations/concept_candidates/LOBELIA.png` — SHA-256 `805aae2a1310e23b84a2876a5ce4dc80052023f8a531cc5d8b2f1df81dbcce0e`
- `plant_illustrations/concept_candidates/MAGNOLIA.png` — SHA-256 `4c5b054536d96712901ea0ed46c77c3e2384c8b30148b7e7a9117c89c7fe0d55`
- `plant_illustrations/concept_candidates/MARIGOLD.png` — SHA-256 `8a63abb8bb42851da22abc1d07361bee54cb864d514198e97540584ccc3cd109`
- `plant_illustrations/concept_candidates/MELONS.png` — SHA-256 `1f8fcfd369a58233efa193b97b97a7481938587f15cf477e2e04f15f0019a87d`
- `plant_illustrations/concept_candidates/MORNING_GLORY.png` — SHA-256 `405dd526e7bb71fe3f1e99d9099539f475d270950a8b6f9ba48389b55dd7b77a`
- `plant_illustrations/concept_candidates/MUSCARI.png` — SHA-256 `52cec1077f28f3b5607acb4bbfb121d5f98c57f9eaf784c79e050b73ce618133`
- `plant_illustrations/concept_candidates/NASTURTIUM.png` — SHA-256 `b4eb2a15edbe1d946942dcc2a51fa9af3fc8abc23ea7bd30abe3740ccaaa1389`
- `plant_illustrations/concept_candidates/NICOTIANA.png` — SHA-256 `be4d3d886e7c2f877f8b9d96c525ae825dfe673cf96d759ff38d63b6c262f97d`
- `plant_illustrations/concept_candidates/NIGELLA.png` — SHA-256 `6aab05631db35016c49aa34ee09895789af6da5dec3cdbeebcc7f74612619a8b`
- `plant_illustrations/concept_candidates/OKRA.png` — SHA-256 `dfce22a5bc6d25f751828bebe2560ac324d552bf74be8e7514988f57e8348f94`
- `plant_illustrations/concept_candidates/OREGANO.png` — SHA-256 `720b195836ecb147e3f045a436fc28ccf412025ca2947b72e8298a02596dca63`
- `plant_illustrations/concept_candidates/ORLAYA.png` — SHA-256 `a77f8b8cca11623209fa86661fe033686f929b69cbc2c36193c3157e641ccff1`
- `plant_illustrations/concept_candidates/ORNAMENTAL_GRASSES.png` — SHA-256 `d906ebd8c53222c4eadf2bc748a59c29c9601034413cdb357d1925772ffd2ee9`
- `plant_illustrations/concept_candidates/OSOBERRY.png` — SHA-256 `3f63425832856f0790d256a05877dc9f61cb8c387a5940bf55a5a4414560d3e1`
- `plant_illustrations/concept_candidates/PANSY.png` — SHA-256 `32ec3721233858b81fa2fbf526a8d28412d7d93ce31dca3285d7cba637ab3a36`
- `plant_illustrations/concept_candidates/PARSLEY.png` — SHA-256 `3989655d6a658187d5c6a718c41a1af7a788950c61bf148e005b27316619419f`
- `plant_illustrations/concept_candidates/PARSNIPS.png` — SHA-256 `3351380dee68245eab5d74e01f89f0b8cbf7bd932d4b61a6f8abe73edd118fcb`
- `plant_illustrations/concept_candidates/PEAR.png` — SHA-256 `a82cf995fade413d7924ac2d4e27e1dcb772fc115bf7937a127d0d1238baf972`
- `plant_illustrations/concept_candidates/PEAS.png` — SHA-256 `2575f747c0f0f5a214f1dbe166a1d62f3fe9410de5cb26c4b7fa70e65e6d5bec`
- `plant_illustrations/concept_candidates/PEONY.png` — SHA-256 `4b198787e2a2e36d150bad4b4da1b89982e9800f8a9d72c54a66a82b30267266`
- `plant_illustrations/concept_candidates/PETUNIAS.png` — SHA-256 `804fb12b6547740438fd88b797f517cf35b645ccd77bd6fc37c3f03ae49b54fa`
- `plant_illustrations/concept_candidates/PHILADELPHUS.png` — SHA-256 `e5e2154f0ea8e3d9820bc6abae8ea10c49adb5a4f11017250d54121d94336b35`
- `plant_illustrations/concept_candidates/PIERIS.png` — SHA-256 `2104575e29da348653f807e1d0fd8359de38347fee3f206d859a600ff3bec733`
- `plant_illustrations/concept_candidates/PLUM.png` — SHA-256 `d3de874f8f7ad54a5f58a795a50d579bc9618d2ff5c2ae383bd5665a2a4d57df`
- `plant_illustrations/concept_candidates/POPPY.png` — SHA-256 `1fd1ad8f2ed028f22216c21f2009fdead49c1ee44ba82c41ea8f20bc0323ddc8`
- `plant_illustrations/concept_candidates/POTATOES.png` — SHA-256 `aa0824c96e7b8720328b861a788dd04ca5dc6f29dc26e5250d83c3646d5ec9c1`
- `plant_illustrations/concept_candidates/PRIMULA.png` — SHA-256 `931945fe62a2ed57e472f936c55cdf0972d1af13bf689fd980856291c68428f3`
- `plant_illustrations/concept_candidates/RASPBERRIES.png` — SHA-256 `8773e6a392923c618fd524cea810c4f6dc477f6c5c8d8a141ef25507ff146878`
- `plant_illustrations/concept_candidates/RED_FLOWERING_CURRANT.png` — SHA-256 `370cbee7cb72788dca89a1d7488991b0dd60fa0550d15eae054da7f63fc413df`
- `plant_illustrations/concept_candidates/RHODODENDRON.png` — SHA-256 `9a5aa07b5a4dfc8cdfb3f7cf7f92d5477584d70383ed5fde0f96a1a7de4f1a72`
- `plant_illustrations/concept_candidates/RHUBARB.png` — SHA-256 `7375d54d8a3280ecfbde37a1d57600bf9412ec633a38d2735cda646cbe20995c`
- `plant_illustrations/concept_candidates/ROSEMARY.png` — SHA-256 `7bde15912105f47f9e625b4cddfa164a6514eafbeade1bc1b8cb939f5efd80c9`
- `plant_illustrations/concept_candidates/ROSES.png` — SHA-256 `b5521683c40838117178f8f73f01b1dbe8433c0e75f3f55c2ef3a4390e33e272`
- `plant_illustrations/concept_candidates/RUDBECKIA.png` — SHA-256 `1e230016b644b22e03c1c25cb1fcb230fbb169000a93dea5a18723fe804c4fc6`
- `plant_illustrations/concept_candidates/SALVIA_NEMOROSA.png` — SHA-256 `7b77ea05654ff4c4f250608d4f459e37ffe3908addaeb58cd604cdd95ecea534`
- `plant_illustrations/concept_candidates/SCABIOSA.png` — SHA-256 `81f6633af3c7a861e49f6b949fa5e484c1e58c0c7512765b2d3ef32dfc80e76b`
- `plant_illustrations/concept_candidates/SEDUM.png` — SHA-256 `92c5a0915286da62ddbb1f30508249d1ca9c8d48609f8ebcec2385c16594e358`
- `plant_illustrations/concept_candidates/SNAPDRAGONS.png` — SHA-256 `40ee3c12b9d6c941eeefc9c84f7cae694e1f18c6ef66b432f1c86994456f1fee`
- `plant_illustrations/concept_candidates/SNOWDROPS.png` — SHA-256 `a1f83f7a2adf4d813f551cb13925d17410d87944d623e02ca850274cb893e1f1`
- `plant_illustrations/concept_candidates/SPINACH.png` — SHA-256 `7bc680f5c182309978f294dea19d447cbb7c5e02872ac614ff1cace1be066ef1`
- `plant_illustrations/concept_candidates/SPIRAEA.png` — SHA-256 `d953a6808bf3db5f32a2bccc33c7d991b5658b550378dad80af93da599fed206`
- `plant_illustrations/concept_candidates/STATICE.png` — SHA-256 `52254f4741462ff22ab97aaf4d656b9adec53eb48c6bdd5eac4a31511d34e01b`
- `plant_illustrations/concept_candidates/STOCKS.png` — SHA-256 `9430397b9755f599bcd4e262c6ddd2510aaf88cebcdc7eec2bfb7b1b13ac13f8`
- `plant_illustrations/concept_candidates/STRAWBERRIES.png` — SHA-256 `64fc83fe2555cabee7dd2c9538afa03fbdd77485133a98b6bb9d53fb83f10861`
- `plant_illustrations/concept_candidates/STRAWFLOWER.png` — SHA-256 `47e9325904a88987a03561cfe3eec7281fd01d74ffdbbdc5e1f81635cf8dc0d2`
- `plant_illustrations/concept_candidates/SUMMER_SQUASH.png` — SHA-256 `d935914ce2ee93334cdff14435a6df55e64f3abfc58f894116ff60c63f5aa3a9`
- `plant_illustrations/concept_candidates/SUNFLOWER.png` — SHA-256 `886376dba1a170fb1e95dd31b3e28726479cd92df12b5e7dd6ba2433dd879457`
- `plant_illustrations/concept_candidates/SWEET_PEA.png` — SHA-256 `8ffb1d594b02b26fda7bc49af243655f0794c68517e4248810d492e0cf617141`
- `plant_illustrations/concept_candidates/SWEET_POTATO.png` — SHA-256 `e4c7dca5e90f5ba23f894be25030b052d712e9237eea7ab76d66ea36156da0f5`
- `plant_illustrations/concept_candidates/SWISS_CHARD.png` — SHA-256 `a86459bf340ec58a581000d7124e89c785549a099e20fefad7f5a66ddbfd01e1`
- `plant_illustrations/concept_candidates/SWORD_FERN.png` — SHA-256 `1be9a173eeae0ee198309b0079cfa5a28befbc93923cd483e693a0acfa3973d9`
- `plant_illustrations/concept_candidates/THYME.png` — SHA-256 `64c2c0788c4eb7fcb4cf7bef4cd18abda4dbe17c9905fc495ffbd328ee49cda4`
- `plant_illustrations/concept_candidates/TOMATOES.png` — SHA-256 `6e3dbb2bcc142cb31728346c17c2c6f91a725403025664b274a37f774554577d`
- `plant_illustrations/concept_candidates/TRILLIUM.png` — SHA-256 `51346d96d850492c11fd3e12a38580f2c39347e00ccd82273988e642c28949af`
- `plant_illustrations/concept_candidates/TULIP.png` — SHA-256 `f690a132aaa0553cb5915b3367103d8b96961262709ba16e3a0b6bb7051ca6a8`
- `plant_illustrations/concept_candidates/WALLFLOWER.png` — SHA-256 `5774688f0fe8985e6e67a037695086c94cf3307c18308d7763e55b8071026f54`
- `plant_illustrations/concept_candidates/WISTERIA.png` — SHA-256 `836d188ba4963df2f750154f4f3f00391146be5062b587ec16df9ae7ca35d204`
- `plant_illustrations/concept_candidates/WITCH_HAZEL.png` — SHA-256 `781f9e4d7ff8fe54290f0dd989735b1ced04171f77ad65b584c45e7100f50043`
- `plant_illustrations/concept_candidates/ZINNIA.png` — SHA-256 `87cba6b42b6b1899e1fe8053f50b0210c64dfc3b2a3805c27716d619e72c2237`
- `plant_illustrations/concept_candidates/candidate_manifest.csv` — SHA-256 `fa9acfaba13b8ce0a4cadc34e6ef26709b8661e1fc199bdb12905bf60830df7e`
- `plant_illustrations/illustration_asset_manifest.csv` — SHA-256 `b67c840eaede6dd9eca09ae3bbdf2e347a89850e9788a9a14464eac5e556fe58`
- `plant_registry.csv` — SHA-256 `5aba284b476990c144b568b7e5f829c2a11e622aa612f0016676f53e9a189f89`
- `plant_verification_register.csv` — SHA-256 `c8c22849fd6ff3c6cafa6de61ac083f9c0227ddc80e02c170943097d854012a2`
- `pyproject.toml` — SHA-256 `a6486b57c3d0e731623982815076160ad86ec0fb45e09e12ae06626f4b00463c`
- `reports/AI_PAGE_VISUAL_INSPECTION.csv` — SHA-256 `1d58f8a3353398ed1fe89f1b203c4b733b38240f8f87a32423ca495f59168057`
- `reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv` — SHA-256 `dd33f5c6a1880f6d547f74a8f4aad1c5036e34926148479e621a9708b54001b9`
- `reports/historical_review/REVIEW_MANIFEST.csv` — SHA-256 `662c0883ca60763dc8afbbdb1f9c6618fe181128f9dce91b4110f0048f4170cb`
- `requirements.lock.txt` — SHA-256 `3be7da9ca82509b9d89d37214ba833ac24384192e2ae0ae836814ff679820839`
- `scripts/validation/build_dependency_graph.py` — SHA-256 `d8e939f53d8c744bd313f1451db590bd53e3950139f86fa5552fc103d67aaa9d`
- `scripts/validation/redundancy_audit.py` — SHA-256 `edab9aa009abced641b6bc1139dcb221de354ffa2b39814510f811014d1c4c6a`
- `src/gardening/cli.py` — SHA-256 `14cf84204ff3a56454dbf565e1ce74776b321eaf67554e7be002d6bcf3239839`
- `src/gardening/reporting/project_reports.py` — SHA-256 `51a96bb0b1c9f9f9bcf2502901462ed023ab299ad411bf49047661c7f04290a2`
- `src/gardening/reporting/repository_inventory.py` — SHA-256 `e172176cabd9c0117662cc0d6d53bbab30b5c99e2f4765437f4ffc6777060df6`
- `src/gardening/validation/hosted_ci.py` — SHA-256 `601045addfac4aef359b0f6f7e198d7c48615b741c08a4251a624ff666b961d5`
- `src/gardening/validation/pipeline.py` — SHA-256 `7bc928bbe2047aa26d5fa7f6ff6ee4019fe7fdc1798b6654df0e0fcf928cbe45`
- `src/gardening/validation/visual_qa.py` — SHA-256 `60d8ac096e623282c28b7616331eefe482efab5190600ad007b1816d02f0616b`
- `src/gardening/verification/dashboard.py` — SHA-256 `b2c1850fe8319b77db4cdb3e6a999360e864dac1cc4f1525a861523683be0302`
- `src/gardening/verification/engine.py` — SHA-256 `d7b8b230ff8199d00796a94d7d1822bafdba711972cac09d71fbf430be185d16`

Automated tests are not run or asserted by this inventory generator. Consult the
test runner and hosted CI runs for the exact commit before release. Human botanical,
calendar, rights, editorial, accessibility, and page-by-page visual review remain
separate gates; this report does not mark them complete.
