# 11 — Fichiers : GD-ROM, ADXF, GSL, AFS, PRS, REL, lecteur asynchrone

_Phase 138, lot 1. Suite de [10-moteur](10-moteur.md). Rédigé le 2026-12-11._

## 1. Rôle et schéma d'appel

Le jeu lit le GD-ROM par deux couches du SDK : **gdFs** (Shinobi, système de fichiers ISO 9660)
et surtout **ADXF** (bibliothèque CRI de Sofdec, lecture par secteurs de 0x800 octets, archives
AFS par partitions). Par-dessus, le jeu a quatre chemins de lecture :

1. **TGStream** : lecture bloquante d'un fichier, cherché d'abord dans l'archive **GSL** de la
   zone ouverte, sinon comme fichier seul. Attente par `loading_wait_frame` (trame réduite).
2. **Lecteur asynchrone** (« TFileServer ») : file de requêtes traitée une étape par trame par
   `async_file_reader_update`.
3. **AFS** : objets tâches (`TObjAfsLoad`, `TObjCMLoadAfsTextureReq`) ou lecteurs AFS des objets
   d'inventaire, avec `ADXF_OpenAfs`.
4. **gdFs direct** : quelques fichiers au démarrage (`manatee.drv`, contrôles de taille,
   `maigo.bin`).

Formats : **PRS** (compression Sega), **PVM** (textures Ninja), **BML** (paquet de modèles),
**REL** (données à relocation en pied de fichier), GSL (archive indexée).

```text
system_init : gdFsInit(8, gdfs_work_area 8C443520, 0x2C8, …)  ; game_system_init : gdFsChangeDir("PSO")
                gdFsEntryErrFuncAll(gdfs_error_callback)

Chargement bloquant (dans un init de mode ou un X_load_assets) :
  load_file / load_file_alloc / load_file_sct / load_rel_file / LoadPvmFileTls / TBinModel_load_bml
   └─ TGStream (8C1A837C) : gstream_find_embedded_file(nom) dans l'index GSL
        ├─ trouvé  : ADXF_Seek dans l'archive GSL ouverte (8C4F0384 gsl_archive)
        └─ absent  : adxf_get_file_size(nom) puis ADXF_Open(nom)
      lecture par blocs : ADXF_ReadNw32 puis attente ADXF_GetStat == 3 avec loading_wait_frame
      si l'entrée GSL est compressée (+0x28) : prs_decompress vers la destination

Chargement asynchrone (une étape par trame) :
  async_file_reader_queue_file / _queue_file_callback / _queue_bml / _enqueue_adxf
   └─ file 8C477BE0 ; async_file_reader_update (appelé par toutes les fonctions de trame)
        état 0 ouvrir → 1 lire les secteurs pleins → 2 dernier secteur → fin (rappel)
        état 3 PVM dans le tampon temporaire ; état 4 BML (LoadBmlExec)

Archives AFS : ADXF_LoadPartition / ADXF_LoadPartitionNw (partition = AFS) puis ADXF_OpenAfs(partition, index)
```

## 2. Couche GD-ROM

| Adresse et nom | Rôle | Preuve / niveau |
|---|---|---|
| 8C375B00 `gdFsInit` | appelé par `system_init` avec 8 poignées et 8C443520 `gdfs_work_area` (0x2C8) ; 8 essais, arrêt sur -0x17 / -0x21 | analyse certaine (`build/src/game/units/TScene.c`) |
| 8C376DF8 `gdFsChangeDir` | `"PSO"` au démarrage ; `"SET"` dans 8C1871D4 `set_events_load_file` (éditeur) | **prouvé** pour `"PSO"` (`tests/mwshc/units/str_Date_01_08_28_10_56_Revi.cpp`) ; `"SET"` probable (`symbols/function-names.csv`) |
| 8C3776F2 `gdFsOpen`, 8C376F3A `gdFsRead`, 8C376E10 `gdFsClose` | lecture directe : `manatee.drv` dans 8C05F9CC `snd_system_init` | **prouvé** (`tests/mwshc/units/unit_8C05F9CC.cpp`) |
| 8C3777A8 `gdFsGetDrvStat`, 8C3777C0 `gdFsReqDrvStat` | état du lecteur ; 6, 7, 9 = plateau ouvert ou disque absent (lu par `frontend_mode_run`) | **prouvé** (`tests/mwshc/units/unit_8C1CC0B0.cpp`) |
| 8C10514C `gdfs_error_flag_clear` | 8C4E8620 `gdfs_error_flag` = 0 | **prouvé** (`tests/mwshc/units/unit_8C10514C.cpp`) |
| 8C105158 `gdfs_error_callback` | erreur -0x17 ou -0x21 (disque retiré, plateau) → `gdfs_error_flag` = 1 | **prouvé** même fichier |
| 8C105170 `gd_drive_poll_status_flag` | 0 si création de personnage (8C42D63C `cm_character_active`) ou téléchargement de quête (8C516FF8 `vm_quest_download_active`) ; 1 si `gdfs_error_flag` ; sinon relance `gdFsReqDrvStat` si l'état vaut 0 ou 6 | **prouvé** même fichier |
| 8C0E9E68 `gd_files_match_sizes` | ouvre chaque fichier d'une table `{nom, taille}` et compare la taille (films, musiques) | probable (`symbols/function-names.csv`) |
| 8C0308EC `system_finish_libraries` | fin des bibliothèques avant `syBtExit` quand le lecteur est ouvert pendant un chargement | probable |

Toutes les fonctions de trame testent `gd_drive_poll_status_flag` et font `change_sequence(0)`
(fin du programme, retour au BIOS) si le disque est retiré. `loading_wait_frame` sort directement
au BIOS (`system_finish_libraries` puis `syBtExit`).

## 3. ADXF (CRI)

Fonctions du SDK utilisées par le jeu (noms et adresses seulement ; `build/src/sdk/`) :

| Adresse et nom | Usage dans le jeu |
|---|---|
| 8C35A29E `ADXF_Open` | fichier seul par nom (TGStream, lecteur asynchrone, GSL) |
| 8C35A37C `ADXF_OpenAfs` | fichier n d'une partition AFS |
| 8C35A5EE `ADXF_ReadNw32` | lecture de n secteurs (0x800) vers un tampon aligné |
| 8C35A97C `ADXF_GetStat` | 3 = lecture finie ; 1 = erreur (vu dans les machines à états AFS) |
| 8C35A428 `ADXF_Close` | fermeture |
| 8C359986 `ADXF_LoadPartition`, 8C359CC4 `ADXF_LoadPartitionNw` | chargement de l'index d'un AFS dans une partition |

8C1050DC `adxf_get_file_size` : `ADXF_Open` puis taille en octets ; -1 si absent (probable,
`symbols/function-names.csv`).

## 4. TGStream et archives GSL

### 4.1 Archive GSL de zone

Une archive GSL est un fichier dont les 6 premiers secteurs sont un index de 256 entrées de 0x30
octets (**prouvé**, `tests/mwshc/units/areas_8C1A8344.cpp`) :

| Offset | Champ |
|---|---|
| +0x00 | nom (0x20 octets, terminé par 0 ; une entrée vide termine l'index) |
| +0x20 | position (en secteurs) dans l'archive |
| +0x24 | taille (octets) |
| +0x28 | taille décompressée (0 : non compressé ; sinon PRS) |
| +0x2C | inutilisé |

| Adresse et nom | Rôle | Preuve |
|---|---|---|
| 8C1A863C `gsl_open_archive` | `ADXF_Open(nom)`, lit l'index dans 8C4ED360, compte les entrées dans 8C4F0388 `gsl_archive_entry_count` ; une seule archive à la fois (8C4F0384 `gsl_archive`) | **prouvé** |
| 8C1A8708 `gsl_close_archive` | `ADXF_Close` ; appelé par les `area_*_init` après la création des objets communs | probable |
| 8C1A8C10 `area_open_gsl_archive` | `gsl_open_archive(area_gsl_file_names[get_current_map_area()])` | **prouvé** |
| 8C1A878C `gstream_find_embedded_file` | recherche du nom dans l'index ouvert | probable |
| 8C1A8C38 `gs_get_file_size` | taille depuis l'index GSL, sinon `adxf_get_file_size` | **prouvé** |
| 8C1A8344 `shop_message_gsl_reset` | remet l'état GSL à zéro (appelé par `TmpBuf_init`) | probable |

### 4.2 Flux `TGStream` (objet local de 0x2C octets)

| Adresse et nom | Rôle | Preuve |
|---|---|---|
| 8C1A837C `TGStream_open` | constructeur : nom, poignée ADXF +0x20, mode +0x24 (0 : prend le tampon temporaire "TGStream"), entrée GSL +0x28 | **prouvé** |
| 8C1A8460 `TGStream_close` | ferme si fichier seul ; rend le tampon temporaire | probable |
| 8C1A84B0 `TGStream_read` | copie depuis le tampon 8C4F0360 `gstream_buffer`, rechargé par blocs de 0x40000 | probable |
| 8C1A85F0 `gs_read_sectors_blocking` | `ADXF_ReadNw32` puis attente de `ADXF_GetStat == 3` avec `loading_wait_frame` | **prouvé** |
| 8C1A8878 `TGStream_gsSctLoadFile` | lecture entière par secteurs ; PRS si l'entrée GSL est compressée ; message "TGStream::gsSctLoadFile Malloc Failed." | probable |
| 8C1A89EC `TGStream_load_file` | fichier entier vers une destination fournie ; -1 si absent | probable |
| 8C1A8B10 `TGStream_load_file_alloc` | `syMalloc` arrondi à 0x800 puis lecture | probable |

### 4.3 Enveloppes appelées par le jeu

| Adresse et nom | Rôle | Appelants (`build/decomp/`) | Preuve |
|---|---|---:|---|
| 8C1050C8 `load_file` | mémorise le nom dans 8C4E6610 `current_load_file_name` puis `TGStream_load_file` | 24 | **prouvé** `tests/mwshc/units/gap_8C104FB4.cpp` |
| 8C105124 `load_file_sct` | idem puis `TGStream_gsSctLoadFile` (modèles, sons) | 4 | **prouvé** même fichier |
| 8C105138 `load_file_alloc` | idem puis `TGStream_load_file_alloc` | 6 | **prouvé** même fichier |
| 8C1054A0 `MallocLoadFilePrc` | ≤ 0x40000 : tampon temporaire, sinon allocation ; puis déchiffrement et PRS (8C1055F8 `psov2_decrypt_prs_decompress_alloc`) ; utilisé pour `%s.pr2` / `%s.pr3` (8C1053C0 `load_pr2_pr3`) | 3 | probable |

## 5. Lecteur asynchrone (`TFileServer`)

**Prouvé** : `tests/mwshc/units/str_TFileServer.cpp` (unité 8C041344..8C041CCC).

### 5.1 Requête (0x68 octets, prise dans 8C477C08 `async_file_reader_heap`)

| Offset | Champ |
|---|---|
| +0x00 | type : 1 fichier, 2 PVM, 4 BML ; 0x100 commencé ; 0x200 annulé |
| +0x04 | numéro de requête |
| +0x08 | nom (0x20) |
| +0x28 | destination |
| +0x2C | taille (octets) |
| +0x30 | secteurs |
| +0x34 | pointeur du drapeau de fin (écrit à la fin) |
| +0x38 | requête suivante |
| +0x3C | liste de textures (PVM) |
| +0x40 | rappel de fin ; +0x44 : son argument (8 octets) |
| +0x64 | objet BML |

### 5.2 Fonctions et globales

| Adresse et nom | Rôle |
|---|---|
| 8C041344 `async_file_reader_init` | `TmpBuf_init`, tampon de 0x800 (8C477BF0 `async_file_reader_buffer`), tas de requêtes de 0x4000 |
| 8C0413D0 `async_file_reader_shutdown` | annule tout, libère |
| 8C041410 `async_file_reader_update` | machine à états 8C477BEC `async_file_reader_state` (§1) ; appelle à la fin 8C1A8804 `async_file_reader_update_hook_stub` (vide) |
| 8C0417E0 `async_file_reader_queue_file` | ouvre le fichier pour sa taille, crée la requête de type 1 |
| 8C0418DC `async_file_reader_queue_file_callback` | idem avec rappel (+0x40) |
| 8C041A1C `async_file_reader_enqueue_adxf` | requête pour `LoadBinModelCallBack` (taille ≤ 0x40000) |
| 8C041C08 `async_file_reader_queue_bml` | requête BML (type 4), seul appelant `TBinModel_load_bml` |
| 8C041B3C `async_file_reader_pop_request` | retire la tête de file |
| 8C041B8C `async_file_reader_complete_request` | pose le drapeau de fin, appelle le rappel, retire la tête |
| 8C0419EC `async_file_reader_cancel_all` | pose 0x200 sur toutes les requêtes |
| 8C041C98 `async_file_reader_cancel_model` | annule la requête d'un modèle |
| 8C041CCC `async_file_reader_flush` | boucle `async_file_reader_update` + `loading_wait_frame` jusqu'à file vide |

Globales : 8C477BE0 `async_file_reader_request` (tête), 8C477BE4 `async_file_reader_cur_request`
(queue), 8C477BE8 `async_file_reader_queued` (nombre), 8C477BEC `async_file_reader_state`.

Le lecteur asynchrone ouvre les fichiers par `ADXF_Open` : il **ne passe pas** par l'index GSL.

## 6. Tampon temporaire partagé (`TmpBuf`)

Un seul tampon de 0x40000 octets (8C4737E4 `bml_tmp_buffer`), prêté à un propriétaire nommé
(probable, `symbols/function-names.csv`) :

| Adresse et nom | Rôle |
|---|---|
| 8C03E604 `TmpBuf_init` / 8C03E644 `TmpBuf_shutdown` | allocation / libération |
| 8C03F054 `TmpBufUseReq` | prend le tampon pour un nom (`"TGStream"`, `"FSVR_READPVM"`, `"LoadPvmFileTls"`, `"LoadBmlExec"`, `"MallocLoadFilePrc"`) ; message "TmpBufUseReq:%s: can't use" s'il est pris |
| 8C03F0A8 `TmpBuf_is_free` | 8C4737F0 `tmpbuf_free` |
| 8C03F0B4 `TmpBufRelease` | rend le tampon ; contrôle du nom (8C4737F4 `tmpbuf_owner`) |
| 8C03F148 `TmpBuf_release_if_owner` | rend sans message |

`TGStream_open` en mode 0 attend que le tampon soit libre en vidant la file asynchrone
(`async_file_reader_flush`) : **prouvé** (`tests/mwshc/units/areas_8C1A8344.cpp`).

## 7. Textures, modèles, PRS

| Adresse et nom | Rôle | Appelants | Preuve |
|---|---|---:|---|
| 8C1188F0 `LoadPvmFileTls` | lit un `.pvm` (≤ 0x40000 : tampon temporaire ; sinon `syMalloc`), construit la liste de textures (`sys_heap_calloc(1, 8 + 44n)`), `njLoadTexturePvmMemory` | 63 | **prouvé** `tests/mwshc/units/str_LoadPvmFileTls_s_load_er.cpp` |
| 8C118BAC `psoLoadTexturePvmFile` | variante vers une liste fournie, extension ajoutée | 5 | **prouvé** même fichier |
| 8C118B48 `psoLoadTexture` | attente de `njLoadTextureReq` | — | **prouvé** même fichier |
| 8C033C84 `load_pvm_into_texlist` | `njSetPvmTextureList` avec 8C4603E0 `pvm_texname_buffer` | — | probable |
| 8C033DC8 `load_texture_prs_pvm` | `%s.prs` → PRS → `njLoadTexturePvmMemory` | — | probable |
| 8C03D954 `TBinModel_load_bml` | paquet `.bml` (modèles, mouvements, textures) ; structure de 0x440 | 139 | probable |
| 8C03E670 `LoadBmlExec` | machine à états BML (état +0x10), appelée par le lecteur asynchrone | — | analyse certaine (chaînes propres) |
| 8C078B28 `prs_decompress` | décompresseur PRS ; rend la taille produite | 20 | probable (non prouvé) |

## 8. Fichiers REL et code reçu

| Adresse et nom | Rôle | Niveau |
|---|---|---|
| 8C105264 `load_rel_file` | si le fichier existe : crée un porteur (`TObject` de vtable 8C270D90 sous 8C4E65D0 `rel_holder_root`), lit le fichier, applique la table de relocation du pied (`-0x20` : position de la table ; `-0x1C` : nombre ; écarts u16 en mots), rend la racine (pied `-0x10`). 31 appelants (`X_load_assets`) | probable |
| 8C105748 `load_rel_file_into` | idem dans un tampon fourni | probable |
| 8C1056E8 `rel_file_release` | retrouve le porteur et libère | probable |
| 8C105244 `rel_holders_delete_all`, 8C105254 `rel_holders_delete_all2` | détruisent tous les porteurs (fin du programme ; changements de mode) | probable |
| 8C09B174 `rel_apply_relocations`, 8C1051C8 `rel_holder_relocate` | relocation seule | probable |
| 8C1058CC `rel_relocate_received_code` | même relocation sur un bloc reçu du serveur ; rend l'adresse d'entrée ; appelé par `cmd_B2_handler` (lot 2) | probable |
| 8C1058FC `psov2_decrypt_load_rel_code` | déchiffrement PSO V2, PRS, relocation, adresse d'entrée | probable |

## 9. AFS

| Adresse et nom | Rôle | Niveau |
|---|---|---|
| 8C034A70 `load_platex_afs_tables` | au démarrage : 0xE partitions `PLATEX*.AFS` (table 8C3011A4) puis `PLZSMPNJ.AFS` (0xD6 entrées) par `ADXF_LoadPartition` | **prouvé** (`tests/mwshc/units/TCharaMaking.cpp`) ; noms des fichiers et table : probable (`symbols/function-names.csv`) |
| 8C140C74 `TObjAfsLoad_ctor` | tâche de lecture AFS (0x3C) : archive +0x24, index +0x28, délai de 900 trames | **prouvé** (`tests/mwshc/units/TObjAfsLoad.cpp`) |
| 8C140DF8 `TObjAfsLoad_start_read` / 8C140E68 `TObjAfsLoad_poll_read` | `ADXF_OpenAfs` puis attente ; verrou unique 8C4EA96C `afs_load_lock` | **prouvé** même fichier |
| 8C13FF40 `TObjCMLoadAfsTextureReq_state_open_read` | textures des personnages ; au plus 3 lectures (8C4EA95C `afs_texture_req_slots`) | probable |
| 8C1938D4 `afs_reader_ctor` | lecteur AFS des objets (`ADXF_LoadPartitionNw`, 3 essais) | probable |
| 8C194160 `item_texture_afs_create` | `ItemTexture.afs` (partition 0xB5, 0xEB fichiers) | probable |
| 8C193A98 `afs_reader_load_file_sync` | lecture bloquante d'un fichier AFS avec `loading_wait_frame` | probable |

## 10. Points d'accroche

1. **Remplacer un fichier** : `TGStream_open` cherche d'abord dans l'index GSL ouvert, puis le
   fichier seul. Pour un fichier qui n'est dans aucune GSL, le nom passé à `ADXF_Open` suffit.
   Tout chargement bloquant écrit le nom dans 8C4E6610 `current_load_file_name` (lecture possible
   par un patch de diagnostic).
2. **Après chaque lecture asynchrone** : 8C1A8804 `async_file_reader_update_hook_stub` est vide et
   appelé à chaque trame par `async_file_reader_update` (crochet par son littéral d'appel).
3. **Rappel de fin** : une requête de `async_file_reader_queue_file_callback` appelle +0x40 avec
   l'argument +0x44 ; un patch peut charger un fichier sans bloquer.
4. **Code chargé** : `psov2_decrypt_load_rel_code` rend une adresse d'entrée après relocation : le
   format REL est le moyen prévu pour charger du code.
5. **Message d'erreur de lecture** : `gdfs_error_callback` est posé par `gdFsEntryErrFuncAll` ;
   son pointeur est dans la table d'erreurs du SDK (note `symbols/function-names.csv` : 8C01BFB0,
   8C443544).

## 11. Pièges

1. **Lecture bloquante ⇒ trame réduite** : pendant `TGStream_*`, `gsl_open_archive`,
   `async_file_reader_flush`, `afs_reader_load_file_sync`, seules `tl_su`, `tl_07`, `tl_particle`
   tournent (`loading_wait_frame`). Un chargement dans un `run_task` fige le jeu.
2. **Tampon temporaire unique** : deux utilisateurs simultanés provoquent "can't use" ; un patch
   qui le garde bloque `TGStream` en mode 0 (attente infinie dans `TGStream_open`).
3. **Une seule archive GSL** à la fois : ouvrir une autre GSL remplace l'index de la zone.
4. **Le lecteur asynchrone ignore les GSL** : un fichier qui n'existe que dans une GSL ne peut pas
   être lu par `async_file_reader_queue_file`.
5. **Alignement** : `ADXF_ReadNw32` lit des secteurs entiers ; les tampons sont arrondis à 0x800.
   Un tampon trop court déborde du dernier secteur.
6. **Disque retiré** : n'importe quelle trame peut finir le programme (`change_sequence(0)`).
7. **REL** : la table de relocation est lue à des positions négatives depuis la fin du fichier ;
   un fichier modifié doit garder son pied.

## 12. Modifier X → regarder Y

- Remplacer un fichier du disque → 8C1A837C `TGStream_open` (ordre GSL puis fichier seul) et
  l'index 8C4ED360.
- Charger un fichier sans bloquer → 8C0418DC `async_file_reader_queue_file_callback`.
- Charger des textures → 8C1188F0 `LoadPvmFileTls`.
- Charger du code ou des données relogeables → 8C105264 `load_rel_file`.
- Changer la réaction à l'ouverture du lecteur → 8C105170 `gd_drive_poll_status_flag`.

## 13. Zones inconnues

- Format exact des fichiers `.pr2` / `.pr3` et rôle de `load_pr2_pr3` (8C1053C0) : à relire.
- Partition ADXF de chaque AFS (numéros) hors `ItemTexture.afs` : table 8C3011A4 à décoder.
- `prs_decompress` n'est pas prouvé ; sa sémantique vient de l'analyse.
- Écriture GSL (mode 8C4F038C `gsl_archive_open`) : code de debug probable, non relu.
