# 67 — Îlots SHC nommés par lecture (phase 15, US1)

_2026-10-18. Sous-agent US1 de la phase 15. Suite de [61](61-kochise-docs.md) et
[63](63-islands-integration.md). Copie Ghidra : `build/ghidra-p15-1`. Rien n'a été écrit dans
`symbols/` : la sortie est `build/p15-us1/names.csv` (format de `symbols/sdk-analysis-names.csv`,
provenance `island-analysis`), à fusionner par l'agent principal. Notes de travail :
`build/p15-us1/notes.md`._

## 0. Résumé

| Résultat | Valeur |
|---|---|
| Fonctions d'îlots nommées par lecture | **717** (toutes `probable`) sur 721 `DEFAULT` des quatre îlots |
| … dont noms d'API ou de bibliothèque prouvés | 99 (documentation, exemple du SDK, trace du jeu, membre de bibliothèque dans le même ordre) |
| … dont noms de rôle (`ssl_`, `x509_`, `asn1_`, `pp_`, `dhc_`, `dns_`, `ask_`, `ua_`, `mdm_scif_`…) | 618 |
| Fusion simulée (`name_functions.py` sur une copie de `symbols/`) | 717/717 retenus ; **aucun effet de bord** sur les autres noms |
| Application sur la copie Ghidra (`ApplyFunctionNames`, `ExportFunctions`) | 717/717 appliqués ; `DEFAULT` 2 112 → **1 393** |
| `named_pct` (copie Ghidra) | 89,4 % → **93,0 %** (octets : 88,2 % → **91,5 %**) |
| Fonctions des îlots encore anonymes | 4 : 3 portent déjà une ligne `speculative` (§5), 1 non nommée (§6) |
| Patterns versés dans [45](45-codegen-patterns.md) | P1.12 (argument rangé dans le délai d'un `bsr`, rendu en r0), P1.13 (talons de commande vers un dispatcheur) |
| Auto-contrôle (20 tirages, graine 2026) | **20/20** conformes (§7) |

## 1. Méthode

1. **Inventaire** : les fonctions `DEFAULT` des plages `range:` de `symbols/source-layout.csv`
   (îlots `access_ppp_tcp`, `dricas_auth`, `shc_misc` ×2). Index du code exporté
   (`build/decomp/*.c`) : appelants, appelés, chaînes et littéraux par fonction (script ad hoc du
   scratchpad, non versionné).
2. **Découpage en modules** par le graphe d'appels, les chaînes de version (`ntAsk 1.07`,
   `ntDhc 1.09`, `ntDns 1.07`, `ntPpp 1.05`, `ntSSL 1.07`, `ntUA 1.07PSO`, `ntDic 1.05`, `ntInf 4.03`),
   les chaînes de trace (`custom\pk_drv.c`, `FStream_Read`, `UA_Query()`) et les appelants du jeu
   (`ime_*`, `lan_network_configure`, `dricas_ua_query`).
3. **Lecture** de chaque fonction dans l'export C, et du désassemblage
   (`sh-elf-objdump … --adjust-vma=0x8C000000`) quand l'export est douteux (talons, retours, P1.12).
   Les fonctions SHC se lisent avec [45](45-codegen-patterns.md) P1.1 et P1.11.
4. **Nom** :
   - nom d'API quand une fonction publique documentée a le même comportement (signature, codes
     de retour, champs lus) : `comkan_*` (ASK), `FAskRom_*` (exemple du SDK), `ntInf*` (AccessStack) ;
   - nom de bibliothèque quand la fonction occupe la place d'un symbole d'un membre R10.1/R11b
     **et** a le même rôle (ordre du membre, champs, codes) : `DPD_*`, `waveMail_*`, `isr_frxi`,
     `load_net_info`, `_ntInfSetCurrentIspNumber`… ;
   - sinon nom de rôle avec le préfixe du module. Jamais de nom d'API sans preuve : par exemple
     les lecteurs SOCKS de `ntInf` 4.03 restent `ntinf_get_socks_*` (R11b n'a que les écrivains).
5. **Contrôle** : unicité, aucune collision avec `functions.csv`, `function-names.csv`,
   `sdk-matches.csv`, `sdk-analysis-names.csv`, `analysis-names.csv` ; simulation de
   `name_functions.py` sur une copie de `symbols/` (717 retenus, 0 effet de bord) ; application
   sur la copie Ghidra.

Aide à la lecture (non versionnée) : un comparateur de squelettes d'opcodes (déplacements
effacés, `difflib`) entre les fonctions anonymes et les membres R10.1/R11b propose des candidats.
Il n'a servi qu'à orienter la lecture ; chaque nom repose sur la lecture du code.

## 2. Sources documentaires (faits courts)

| Source (hors dépôt) | Fait utilisé |
|---|---|
| `../misc/katana-sdk-2.00j/…/Group48/ask.pdf` (Embedded ASK Ver. 3.1, ACCESS 1998) | API simple : `comkan_init(void)` ; `comkan_henkan(outbuf, outsize, inbuf, insize, direction)` rend le nombre de candidats, copie le premier (0) ou le dernier (1), copie l'entrée et rend 1 si rien n'est converti ; `comkan_nextkouho`/`comkan_prevkouho` bouclent ; ordre kanji → hiragana → katakana |
| `…/Group139/askdic.c`, `iaskdic.h` (exemple « ASK Dictionary ROM Interface ») | `FAskRom_Open/Close/Read/Write/Seek` : ROM en mémoire ; `Open` rend 1 ; `Close` 0 ; `Write` -1 ; `Seek` SET/CUR/END |
| `../misc/kochise-dreamcast-docs/text/AccessStack.txt` (R10.1) | structures `NetworkInfo` / `NetworkAccessInfo` (déplacements des champs) et 18 fonctions `ntInf*` |
| R10.1 `Mwerks/*.elf.lib` (`ppp`, `socket`, `wave`, `dmcast`, `nt_utl`) | ordre des membres, codes `AT_apiCall` (0x4110 ouverture, 0x4113 fermeture, 0x4115 abandon = `AvetcpAbort`, 0x4117 état, 0x4120/0x4121 UDP), codes d'erreur des pilotes de paquets |
| R11b `nt_inf2.obj`, `nt_inf2_set.obj`, `netinfus.obj` | déplacements des champs de `ntInf` 5.00 (0x784, 0x78C, 0x790, 0x7A4, 0x7C4, 0x9D2, 0x9DC, 0x9E0, 0xA14…) et ordre des lecteurs |

## 3. Résultats par îlot

### 3.1 PPP/TCP d'ACCESS (8C1F30F8–8C206350) : 396 noms

| Module | Plage | Noms | Repères |
|---|---|---:|---|
| moteur kana-kanji ASK (`ntAsk`) | 8C1F30F8–8C1FA3F8 | 254 | 24 talons de commande (P1.13 ; codes 0xF..0x28) et dispatcheur 8C1F5C28 ; `comkan_init` (appelée par `game_system_init`), `comkan_henkan`, `comkan_nextkouho`, `comkan_prevkouho` ; romaji → kana ; segments et phrases ; notation des connexions ; candidats et pages ; dictionnaire système (index, cache de blocs, fréquences) ; dictionnaire d'apprentissage (8 pages de 0x400 octets) ; nombres en kanji |
| ROM du dictionnaire (`ntDic`) | 8C1FA3F8–8C1FA4CC | 4 | `FAskRom_Open/Close/Read/Seek`, même code que `askdic.c` (taille 0x56000, début 8C296274 « ASK Copyright ») |
| DHCP (`ntDhc` 1.09) | 8C1FA4CC–8C1FBB38 | 29 | automate DISCOVER/REQUEST/renouvellement/reliaison/RELEASE, messages (options 53, 61, 55, 50, 54, 12), analyse du bail ; appelé par `lan_network_configure` |
| DNS (statiques de `dns.obj`) | 8C1FBB38–8C1FBEEC | 11 | tickets, socket UDP, encodage des labels, requête vers le port 53 |
| PPP (statiques de `ppp.elf.lib`) | 8C1FBEEC–8C2047AC | 69 | `DPD_driver_info`/`access_type`/`terminate`/`as_send_pkt` ; tramage HDLC ; CHAP, PAP ; options et automates LCP/IPCP ; VJ |
| modem | 8C2047AC–8C206350 | 29 | implémentation B (modem externe sur la SCIF, `mdm_scif_*`) de l'aiguillage `mdm*` de [61] §3.4 ; deux fonctions de A (`mdmWrite_8C204B02`, `mdmFinish_8C204FFE`) |

### 3.2 Dricas / SSL / navigateur (8C22F586–8C23A096) : 263 noms

| Module | Noms | Repères |
|---|---:|---|
| grands entiers (`ssl_bn_*`) et allocation | 34 | division longue, multiplication, exponentiation modulaire, décalages ; `ssl_malloc`/`ssl_free` vers le tas du module |
| ASN.1 / X.509 | 26 | TLV DER, `UTCTime`, OID des attributs (2.5.4.x, e-mail), certificat, nom distinctif en texte (`CN="…"`) |
| vérification de chaîne, magasin racine | 29 | DigestInfo MD2/MD5/SHA-1, RSA public, magasin de certificats dans 16 fichiers mémoire |
| DES, MD2, MD5 | 26 | DES-CBC et triple DES ; MD2 et MD5 de type RSAREF |
| aléatoire, RC4, RSA, SHA-1 | 26 | générateur à graine (code d'erreur 0x408 de RSAREF), bourrage PKCS#1 types 1 et 2 |
| protocole SSLv3/SSLv2 | 77 | poignée de main client, enregistrements, MAC SSLv3, dérivation des clés, alertes |
| `ntUA` (authentification Dricas) | 21 | `UA_Query` (trace du jeu `UA_Query() ReturnCode %d` ; talon qui rend 0 dans ce build), automate complet `ua_auth_query` (DNS `auth01.dricas.com`, SSL, `POST /cgi-bin/auth.cgi`), en-têtes `Reject_cause`/`Limit_date`/`Illegal_user` |
| `waveMail` | 11 | 8 noms du membre `miniwave.obj` dans le même ordre (`strncmp_nocase`, `isdigit`, `memcpy`, `memcmp`, `memset`, `format_substring` (P1.12), `strcat`, `strstr_substring`) ; base64 ; recherche sans casse |
| tas, flux, temps | 13 | tas à blocs marqués 0xAF ; `FStream_Read` (trace) et ses voisins ; secondes ↔ `struct tm` par l'horloge RTC |

### 3.3 `shc_misc` : 58 noms

- 8C23C08C–8C23CA08 : `isr_frxi`, `isr_ftxi` (compteurs `.bss` dans l'ordre de `sh4scif_.obj`) ;
  trois statiques de `vsyncpro.obj` (tâches PPP et TCP/IP, gestionnaire de trame).
- 8C23E330–8C23FC86 : `ntInf` 4.03. 12 lecteurs documentés (AccessStack ABX-12..24), 22 lecteurs
  aux déplacements et à l'ordre de `nt_inf2.obj` (R11b), 3 statiques R11b (`_ntInfSet*`),
  `load_net_info`, `copyPhoneNumber`, contrôles de validité et 3 fonctions de configuration
  appelées par `isp_config_load_dialup_entries`.

## 4. Points notables

- **Fausses fonctions `caseD_*`** : Ghidra a créé 16 « fonctions » `caseD_f`..`caseD_25` dans le
  `switch` du dispatcheur ASK 8C1F5C28 (P1.13). Elles ne sont pas des fonctions du source.
- **Débuts de fonction manquants** (non nommés, rien n'est écrit) : 8C23984C (`waveMail_strncmp`,
  40 octets, après le pool de `waveMail_strcmp_nocase`) ; 8C238FDE..8C239576
  (`waveMail_convert_to_internal_text` probable, 1 432 octets sans début) ; 8C23F684 (lecteur
  `ntInf` de 22 octets) ; `scif_close`..`scif_isbreak` entre 8C23C226 et 8C23C334.
- **`UA_Query` est un talon** : 8C23859C rend toujours 0 ; l'automate complet 8C2385A0
  (`ua_auth_query`) n'est appelé par personne dans ce build (authentification Dricas désactivée
  dans la version USA ?). Observation, sans conséquence sur les noms.
- **Écritures du dictionnaire** : `ask_file_write` rend -1 (dictionnaire en ROM) ; les fonctions
  d'enregistrement de mots et de sauvegarde existent mais échouent toujours.

## 5. Propositions pour l'agent principal

1. Fusionner `build/p15-us1/names.csv` (717 lignes) dans `symbols/sdk-analysis-names.csv`.
2. Trois adresses ont déjà une ligne `speculative` d'`analysis-names.csv` : 8C23C334
   (`db_serial_isr_receive`), 8C23C454 (`db_serial_isr_transmit`), 8C23E330
   (`flash_mng_wait_done`). La simulation applique bien les noms de ce fichier. Garder ces lignes
   `speculative` ou les retirer ; par cohérence, renommer aussi 8C23C4E8/8C23C620
   (`db_serial_isr_error`/`_break`) en `isr_feri`/`isr_fbri` (ordre de `sh4scif_.obj`).
3. Trois lignes `speculative` existantes sont confirmées par la lecture et pourraient passer
   `probable` : `DPD_reset_interface` 8C1FDC68 (rend -15 = `CANT_RESET` des pilotes de paquets si
   d'autres poignées sont ouvertes), `waveMail_format_int` 8C238AAE (entier signé en décimal),
   `waveMail_strcmp_nocase` 8C2397FC (comparaison sans casse, -1/0/1).
4. Sens des noms `mdm*` ([63] §1.3) : `mdmWrite` nu est sur l'aiguillage 8C205FD6 ; le code de A
   est nommé ici `mdmWrite_8C204B02`. À inverser avec le reste si la décision change.

## 6. Impasses

- **8C1F3A0C** (42 octets, sans appelant) : rend le bit 0x2000 de la table des demi-chasses
  8C294CF2 ; rôle de ce bit non établi. Non nommée.
- **Noms exacts des statiques** : les membres R10.1 n'ont aucun symbole local (ni Mwerks ni GNU) ;
  les statiques PPP, DNS, IPCP/LCP/PAP/CHAP portent des noms de rôle (`pp_lcp_option`…), pas des
  noms KA9Q supposés.
- **ASK** : aucune bibliothèque ; seuls l'API simple (`comkan_*`) et l'interface ROM (`FAskRom_*`)
  sont documentées. Les quatre règles de notation (8C1F3488, 8C1F3574, 8C1F35F6, 8C1F371E) sont
  nommées par les plages de codes qu'elles testent ; le sens exact des parties du discours n'est
  pas documenté.
- **SSL** : pas de bibliothèque `ntSSL` ; les fonctions RSAREF (MD2, MD5, `R_Random*`) sont
  reconnaissables mais les codes d'erreur RSA (100/200/300) diffèrent : noms de rôle.
- Documentation `.ppt`/`.pps` non lue (pas de convertisseur), comme en [61].

## 7. Auto-contrôle (20 tirages, graine 2026)

`random.Random(2026).sample(lignes triées par adresse, 20)` sur `names.csv`. Chaque fonction est
relue dans l'export et, pour cinq d'entre elles, au désassemblage.

| Adresse | Nom | Contrôle | Verdict |
|---|---|---|---|
| 8C1F674A | `ask_udic_node_free` | `mov.l @r5,r3 ; mov.l r3,@(4,r4) ; rts ; mov.l r4,@r5` (r5 = 8C4FA7A4) | conforme |
| 8C201A34 | `pp_ipcp_makereq` | alloue un mbuf puis `pp_ipcp_makeoptions` avec les options locales +0x28 | conforme |
| 8C233CA4 | `ssl_random_generate` | 0x408 si des octets manquent ; blocs de 16 octets ; compteur incrémenté | conforme |
| 8C234242 | `ssl_rsa_public_op` | `ssl_bn_from_bytes` (e +0x84, n +4) puis `ssl_bn_mod_exp` | conforme |
| 8C23C7E0 | `vs_vsync_handler` | installé par `syChainAddHandler(0x900)` ; `ModemMainCall` ; bascules de contexte | conforme |
| 8C1F5B98 | `ask_free_list_10` | boucle sur le lien +0x10 vers `ask_node_free` (désassemblé) | conforme |
| 8C1F91A8 | `comkan_henkan` | cinq arguments, borne 0x29, premier/dernier candidat, copie si rien | conforme |
| 8C238120 | `ua_tcp_abort` | `mov.w 0x4115,r4 ; jsr AT_apiCall` ; 0x4115 = `AvetcpAbort` (R10.1) | conforme |
| 8C2389FE | `waveMail_memcpy` | copie octet par octet ; `rts ; mov r4,r0` (désassemblé) | conforme |
| 8C2364E4 | `ssl2_write_handshake` | `jsr ssl2_write_record` ; rend 0 ou l'erreur (désassemblé) | conforme |
| 8C2301F2 | `x509_name_append` | `strlen` ; 0x107 si trop long ; zéro final ; curseur avancé | conforme |
| 8C236CE2 | `ssl_rc4_encrypt` | `rc4_crypt(+0x178)` pour les algorithmes 4/5 | conforme |
| 8C235B84 | `ssl2_generate_key_material` | MD5 avec '0'/'1' (8C2ED350/354), défi, identifiant | conforme |
| 8C233418 | `ssl_md2_final` | bourrage par la table 8C3449B8 ; somme de contrôle ; effacement 0x34 | conforme |
| 8C237818 | `ssl_read_memmove` | copie avec recouvrement, appelée par `ssl_read_data` | conforme |
| 8C231342 | `x509_parse_validity` | deux `asn1_get_utctime` vers +0x148/+0x14C | conforme |
| 8C1F9F64 | `ask_phrase_insert` | insertion après les nœuds de longueur ≥ ; liste décroissante | conforme |
| 8C1F31C8 | `ask_phrase_lookahead` | maximum de `ask_phrase_pair_score` sur les phrases suivantes | conforme |
| 8C238552 | `ua_init` | état 0, descripteur 0xFFFF, ticket -1 ; appelée par `dricas_ua_query` avant la boucle | conforme |
| 8C1F58B8 | `ask_prev_candidate_page` | code 0x16 ; `case 0x16` → page précédente (8C1F45CC) | conforme |

Verdict : **20/20**.

## 8. Fichiers

- `build/p15-us1/names.csv` (717 lignes), `build/p15-us1/notes.md` ;
- `docs/45-codegen-patterns.md` : P1.12 et P1.13, deux lignes d'index ;
- ce document.
