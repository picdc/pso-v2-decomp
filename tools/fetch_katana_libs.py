#!/usr/bin/env python3
"""Fetch and verify the Katana SDK R10.1 libraries (outside the repository).

Source: public repository Kochise/dreamcast-docs, commit 58027aeb669a80aa783a6d2cdcd2d161fd50d359,
directory "SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/Lib/":
  Lib/Mwerks/*  -> <dest>/Mwerks/   (CodeWarrior variant, ELF archives/objects)
  Lib/Gnu/*     -> <dest>/Gnu/      (GNU variant, ELF .a/.obj)
  Lib/*         -> <dest>/Hitachi/  (Hitachi SYSROF .lib/.obj)
Default <dest>: tools/external/katana-sdk-r10.1 (next to the repository). These files are SEGA SDK
binaries: local analysis use only, never committed or redistributed (docs/16-sdk-libraries.md).
They are data (object archives): nothing here executes them.

Every file is checked against the size and sha256 below (computed on 2026-10-16 after checking
the git blob sha1 given by the GitHub tree API). Files already present and valid are kept.

Usage: python3 tools/fetch_katana_libs.py [--dest DIR] [--check]
  --check  verify only, download nothing (exit 1 if a file is missing or differs)
"""

import hashlib
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "58027aeb669a80aa783a6d2cdcd2d161fd50d359"
BASE = "SDK/EXES/INSTALL KATANA SDK/INPUT/R10.1_000518/Lib/"
RAW = "https://raw.githubusercontent.com/Kochise/dreamcast-docs/"

# sha256  size  local path (variant/file)
MANIFEST = """
1f0a0648b4a51ce49adbb951360e529ebd5460f4a2d26de74b2652389a0369ad  8779  Gnu/aip.obj
293e829a2a95ef1c3dd2594773f0c8a84cf5a0a2cfaf1089a784390dad30b15a  752  Gnu/close.obj
ded9fe6edba6e0cb20a25f40a6366da643969281eb67cbc7d99fdd4f82ce11c8  106988  Gnu/libaudio64.a
93995ba7c9542f93cb8888f2a83ca615d37e0c0e2c9346c3ea59045eb5f4c4b9  125782  Gnu/libcri_adxs.a
988796c74412db3e1c4966adb773e86fae1c7a19629f4b1fa514356372119c3a  4602  Gnu/libcri_fsel.a
0976fa818afc450ee72f2aad775066ffa5a72195abf040e68579e0cb84c5b8a8  4680  Gnu/libcri_fsk2.a
0883f3dfad1487782a6de7cf377a973d97a696198b571f24a1512fe03c5167be  12134  Gnu/libcri_san.a
7e0a61fc34400cc6b60cd2219a366ab9ee8e401beafdf613ff30d2f85ea88f56  14328  Gnu/libdclan.a
e10d8371846867585465379c1533a9b26b6a8d45da4f4560b044ed90386206d1  11676  Gnu/libdmcast.a
6e4e904dd59f7f7a3be82ce8401c0e307fe49f29188c958f79a8275315290cf6  3574  Gnu/libdns.a
ca4d9cd17ed1e604fd52f2edf867f30dc9c47cbbd3e9d4087dd743f0c70afb08  116142  Gnu/libduck_tm.a
19ff49ac0b2d6801c2eb8ef3fa75e6a7b3449807bfe7114e5508bae4564c3d8c  15646  Gnu/libginsu.a
458abb6c5dd2f7a00b8ebe8839d0d4b8c7f5405176bd40f100dd7f4c69ecb74c  227352  Gnu/libkage.a
8be1e7cfeefae62ecafdb76dedbbad50777058b43089c14f75020aab25a16f0c  29110  Gnu/libkage_utd.a
aa9c8c71728a2947d9971e97cb43d67c69f32b120c130aece23c061a4ad43a3e  428806  Gnu/libkamui2.a
19998d23f909759f1592c128985bd72d2ef529dfd71800ed5fd5472abad0a486  518308  Gnu/libkamui2_d.a
8f079a34cde3b66cf72c817dcd8221d01566f4ab26dae5b8173a5c3d4ccc901d  19914  Gnu/libkmutil.a
4a1d84fbacd554bb2df6fa8b624ba0f81cc0cccff8456bfa012001c7726d38c1  19914  Gnu/libkmutil_d.a
e9ad62a9fa362efd649b99712509ebe758c679ea9e4553d73e8d6f1044a8d0d3  43396  Gnu/libmdmapi.a
49e5ac5fb211285991373ec3d4d9cfc59d8315b8ab6f007ee8709f1ce7d79319  382198  Gnu/libmodem.a
e02e8b75a405cd3979efc29acd09e3ecf46b6850d2dc0a04337cf6a36f2592e4  43112  Gnu/libmp1a_l2.a
5e96ccdc74c241cc77395c7c48d1bf7617241d06d8d13686a2cbdbe72f09e4a3  6098  Gnu/libnetuu.a
a1c6eba4261e31d49f8ad6b4502e7a25f1c5f3212302aad35f379a0e30bfcaf7  199106  Gnu/libnindows.a
650d78a212313b9eb8059bf068b5ad4d0154158ec51789573d332116aff73735  2238028  Gnu/libninja.a
5cc1b989f7b39b9c8192818d20c34a4db01e45dac4b32811e96495b673118e07  5880  Gnu/libnt_utl.a
d84deae56331f939cf0471db58d771be4747239ffec5a1255fe1de6e984b2260  84972  Gnu/libppp.a
29913c41be0a8b715507a52cd328c95acd21dd534aeac74e25cd655b9bacba59  256484  Gnu/libpwnet.a
f5ce9b12927b6b7a1334071c2d64719583d05cb14ff3dea3d42119221d1c1f20  254850  Gnu/libpwnetd.a
320222fd315cb3a4dc0788747b1825262482c5d6867d435f208e26e2a817dc88  1424  Gnu/libsg_dpldr.a
fd8a5faf5cf2984c9a206d26abfa1d6474c4f39c00e66558beea80e739ebbbb1  126782  Gnu/libsg_mw.a
b630e6869bccc959d843d8a08c077aa5ea49ee89ad95d294cc1c0f4d43f4239c  125402  Gnu/libsg_mwa64.a
60821a7ab8e0ea26e31077058cc77d0f82c51fd61f805e2916cf676bad53d519  122844  Gnu/libsg_mwk2.a
967a093977a0c6a318c6fcd2f0387993231e48d77f113f9467d3babbb57a0360  121464  Gnu/libsg_mwk2a.a
6ca004810ce571363146c419d5a29cb6a859f263900c2c0b1e795c2d42a225e7  6358  Gnu/libsg_mwwav.a
21f90bbd6772a715a1d989e11ec325a0c1eff3db0a2f34ee429fae0bfcb9b1e0  303326  Gnu/libsg_sd.a
8337fe9a2123e46cba34a2b1ac388950ac60466e2b11e059f6613d36bf542cc4  1338  Gnu/libsg_sydds.a
f52510f1b967657c782333adcb2898dac1bcb6890ca58f90617522cd6c0516b7  424260  Gnu/libsh4nlfzn.a
fff8a8dda8f7dfcd517ebf88b53eb941d2b227d7ba2e0e75041305b0ed7c6dd2  424132  Gnu/libsh4nlfzz.a
6aa21633ca8d5126c3714c2d23df6909e3bc65b27e8432ef52ccdb63400ec00c  269170  Gnu/libshinobi.a
2e430cf53a4bb9d01a8e627e5f2eec5d776af9fe4c21a6bf35818867c4dd43ac  54006  Gnu/libsocket.a
dff3783c24c3f38f197654466fed69d88c5c44d5926cd3c54ccc1345440d79f8  414998  Gnu/libsofdec.a
f310b090bd279a6d072bbaf7601b02f960ae61570a2e3560d684c507859b8910  419236  Gnu/libsofdecfx.a
3bb9ba144c9a51e479c63681d3db49c7b962db1a1443b6c607af6e31e1f92d69  99002  Gnu/libtcp.a
1c472e3ff542837d80cb002a5e78e1fed7c05c312466dec0c8a68b4bcfd269da  11130  Gnu/libwave.a
f1552a67eec6f87427cad9b3b3dc253fdc8575865c6834a5ada2e3f70431e347  77830  Gnu/libwavemail.a
5590df4ba4fe1e5b72de94c58aed545e5c62d22107c398fbe92e22143a678f5c  1312  Gnu/lock.obj
d2a997d8be50e30b4a804f4c48e322907f0caa16574c96695a43603acf44ec3d  692  Gnu/lseek.obj
52ed1c44daeca654036f1bf1c40d20499e362253e22b15189d1e93ea6560f6c0  1268  Gnu/open.obj
fd9cd9a2ad1ba4c238ef805192c8ac6863f0f05530e64aab9774a6c364634df6  688  Gnu/read.obj
2ecd606279e2015ca32880ff97ed67fffe0a806bb6ff989e984242093df6c336  624  Gnu/sg_are00.obj
523d1fc5e3b0c8dee27af3bd4b989ec8a26127113e7f1166747ec2ad161000a7  624  Gnu/sg_are01.obj
d52d1796f13f1c512f916d2360ef2081354b846616ceb9e459e691ba6ab2fe1e  624  Gnu/sg_are02.obj
ace0203c27cbe034eb948abb0d91ec83dc48144d26021a59582e88d98101f12e  624  Gnu/sg_are03.obj
4494b659dc7284f317cf7864899b009a6af031f107391371b62a23018a9a95da  624  Gnu/sg_are04.obj
9201a85785d6e1c5152e2120e9d4331df8fd2945b9b0ae37cc9c9c42a12fc2b6  624  Gnu/sg_are05.obj
89f356cb8cbc59859c9285321d7399f3972d9b4ba08fc47ad3212ffd906dc791  624  Gnu/sg_are06.obj
716fa3b3fa8176ebe5b1a75037e0eef134c2dbf447af61e030cea5683eb4b763  624  Gnu/sg_areec.obj
78f478e5094a5812456c20ad7b7e042d06ca1f7fea60eb8daaf052930b0a6193  624  Gnu/sg_arejp.obj
2d3f1f9f027ffe2c42cd12793a70fc775e0910f5541dc8a062d52bb926237123  624  Gnu/sg_areus.obj
33697102e8a846d4290d48a11b1f508b980cce1354d247d876dd14dd2f8ddfd5  10857  Gnu/sg_ini.obj
8e894258499a04bc34b33b2d413ac986f19e313bf1bb83babc1e161a59daf6bd  13925  Gnu/sg_sec.obj
c090441450da6a9f65a7af20533b16f5035f79add03e8f042ca2ba55a7a66500  1464  Gnu/snasm.obj
97d2118f9e8edc1026f74a6ceb629de5186331111ffee46158081c7d5f90c502  15284  Gnu/strt1.obj
2bb0ae9aecf6aadff1e4786c5d6303b6c7befcc544bf0b152085f82085ea4aa8  1812  Gnu/strt2.obj
9f67f7ad58f6e05d35813aa2d28cc391928cfa5b55f6fea42a867cddd316dc65  1928  Gnu/syscalls.obj
200d59c9700df1694ba6028c31e2e165d9c09224af7ffa8e49ae23ce8a03ce56  848  Gnu/systemid.obj
8d6d5d86e523ec79af8b900f946d2b5b974730617b26327243aac39467979b33  1099  Gnu/toc.obj
3fba80ae913ec1477edcc625b3438f9411d3cfd7e29cb07022c3a8cf55db500f  692  Gnu/write.obj
22cfaebd28655a63c6266530e4205c1175ef255ecea55c527dd2297c6b4079fd  588  Gnu/zero.obj
594c0f04e96d7c556d4a9e37c9b7fafe109b8ef14724d5bc38203500038f6cbe  5635  Hitachi/NetUU.lib
adb483dca7f2651a9bba02b6dd91b02b0cdb11f8b22522126c1099c8428eb76e  8864  Hitachi/aip.obj
30116158f0c405178042495fc0148cf5bcb2c3925f7d0fb612f1962807303ad2  104963  Hitachi/audio64.lib
ffac34d62f2117014a6fe4415d6f350c53c7907e8827620c813c234ca4f3bff4  1702  Hitachi/close.obj
c87b78ba8be83778ae8f8208bbe03531ae565f91da115fa50e4b0e5bb92e3147  120579  Hitachi/cri_adxs.lib
ede802f01dbca26122a2b67f01da30aeae1818c890295fb9c1deb59c106b4af3  4611  Hitachi/cri_fsel.lib
a8a9a32b754153e0995162462d474c140d938c86ab9e60d19baaff78ec1d4a82  4611  Hitachi/cri_fsk2.lib
3cdc686ace74122fa0bd10c150fc18ff51444e8be691623e2443fb9072f59137  12291  Hitachi/cri_san.lib
a00ea829fc95509b6049e58f86a5b8f1e09819fcbd436c1ffeb70d2ef80c0a0a  12291  Hitachi/dclan.lib
5ad47647af879abdf8d6ccd3ffaf655c44d9f52233813515b4f345f7aa6e63d8  10243  Hitachi/dmcast.lib
d62167d161453db3a616eb870d19f89da9daae134385664993ff7ca99a429e25  3843  Hitachi/dns.lib
2ab4e2eea1c06a574a61d505c4051de917efb38fc71f1696acc61a96b520aa4d  93187  Hitachi/duck_tm.lib
d998e95962bb5781328cca76eb011932511b49fe6a548a1a21b75d9a82b500b5  7427  Hitachi/ginsu.lib
c54a2ebda9217dcbdbdee9a30165a86896d025ebda08e575d02b753d9f5e4d8c  215299  Hitachi/kage.lib
ae59299dbaf04d9e17438ca3f73d4c3f052e30a41673d5b10fc37481389d612c  25603  Hitachi/kage_utd.lib
2dad525cd99fca60ee0e5c0254ec2aced83e130dcec8da00e2a365750a67065d  293379  Hitachi/kamui2.lib
2106463929bd3a5cdf1da16c9486dfa3d6b553e370d9de2b87d35cf1a7bd6bfe  379907  Hitachi/kamui2_d.lib
8c148310f631eab51e10a3ba5b89d35e3292eec55cd2f306efe3a971d7e4c339  16131  Hitachi/kmutil.lib
b8deb18a0971483e92f1cd007341fd983683072a804f9cfeef457478c020b1bf  16131  Hitachi/kmutil_d.lib
6e425e0220df34682191d048634b99e634a378cd8c98b87f293008f3f7038943  4815  Hitachi/lock.obj
e98e0df4114cdea32866073f42519453485046a73df392553ba6a3139d3c3866  1592  Hitachi/lseek.obj
a2388a134a1ce15e06763b9b467588cae7983de0fd932904426468b9fc60b56a  44291  Hitachi/mdmapi.lib
0a35b51759fc60cf185ebe5389e251153f35ef2cbaea800fc81c04d60b8551d0  362499  Hitachi/modem.lib
598d94321eba55e9089b4265a3baf184da3888e03624c0229ce1caaacbd9e2e9  42755  Hitachi/mp1a_l2.lib
e1fa882e97995594ceb4c42277d392f5343278b981e4bdb91ad339a083ca4975  198915  Hitachi/nindows.lib
79cdf98bab40beb89724b9b2a4242a19bcd701c6e46529e637136aa492a87f8c  2060547  Hitachi/ninja.lib
927cd4a4dcdae87d852e0846023348277e4e6a47c5dee24e181834b909ea51f1  5379  Hitachi/nt_utl.lib
0c5df4484ba9987d0241fd9b84d10eafc7f40ac434b0eed0686bc235e4da4c2f  3676  Hitachi/open.obj
cbf3f4e91490282dfd4a19007b8b40373f8d824b500aaf88a9074f24f08a728c  76291  Hitachi/ppp.lib
0c461244b0329d29b84e5394eb47373794889b563e879b68b847ff053d31f4da  208643  Hitachi/pwnet.lib
815b548d9108e3e93589fce103ae6c5c5e91ebe9c9f9831b42e9bd0b9737a1af  206851  Hitachi/pwnetd.lib
d28688b9942de31c7b26d6a465f989dfd04a2fca19155cb51426eabd05c98e37  1587  Hitachi/read.obj
158c8c8e4dff0fa7f75cc0c33abd37cea07615f1f43f6216c6b332ce41fad488  186  Hitachi/sg_are00.obj
ef7b949156d10a09fa2666001a1a46aefe28cd8470a13f77a43a3a879843af51  186  Hitachi/sg_are01.obj
10f3b786d0d015aa77dd0516c6bf2506523872eb6364b7ab0d38ccfed6cb16e6  186  Hitachi/sg_are02.obj
40d5d7eebd14b9240b555baf88d1e0f4c9fda0448fd063986e826fc3cc7ba1d9  186  Hitachi/sg_are03.obj
0f2ed4a58fae531c4c16cca071d8cc0e793e83d005ff3f1abc33497e1005bb27  186  Hitachi/sg_are04.obj
f8a1bd0f3c497df84f47629d9afcbbe4a2a464b8a26b56ae444b5c8d5054c13e  186  Hitachi/sg_are05.obj
20ccbe070c9ac81fff2256849b0fedf5fb7f0caa3ea8c988449dbb035c736d22  186  Hitachi/sg_are06.obj
10a412d4742f3e83c6f258b391cd6406df97566b6bdd207b35e6c98e33258396  186  Hitachi/sg_areec.obj
7ff5588caea6e48993cf5b4059f232f4fe4ed17321dc6d2e98f97a995f0e5a5f  186  Hitachi/sg_arejp.obj
1690d55220da9a1c8e589486293f26f2c59a53f44f3d5f38177a51b43cf1dae3  186  Hitachi/sg_areus.obj
87baf555525c30ad6fc826207ff38fdff7c79175930583ddb8e4cf9fb6e71b7d  1539  Hitachi/sg_dpldr.lib
29b7fa594956ff5281e3878fecd87ee657d955478bd78021f05c4cfca1dfa41d  11069  Hitachi/sg_ini.obj
895f8617e11044fb61855b7bb8c73e25700128410d18039f02eb18942fff6178  119811  Hitachi/sg_mw.lib
6fb20d6479a63cff29e126651f508944c98990a028ba96c0ec47b71e97ba9dbb  118275  Hitachi/sg_mwa64.lib
15f24316fa818447aba0f66f83705306e6c8a0a1531d1a375450c5565f4c6929  116739  Hitachi/sg_mwk2.lib
265d8cc7913df7998eeabb025c93af3531bbef986682e33dd522eae53f15596e  115203  Hitachi/sg_mwk2a.lib
7e29ffb6026a82335ce9758be258ba51edef06014759a11637c4aaceacccfb35  6147  Hitachi/sg_mwwav.lib
ab0324df52ebeb2622cfc7c81e6e41c0fc259035faf451c4541cc0f3c053b979  192003  Hitachi/sg_sd.lib
0659f83ed52630f93222965cbb10df2b54cafde8a6ccd76b58032d11fe0a7f50  14343  Hitachi/sg_sec.obj
ecc087ae5ab358a0ca91abbd016c10b1e2dd97093dc08117aa420557911e485f  1539  Hitachi/sg_syDds.lib
dcad36ed31a0ef2b854864ce33b49aac678a596855738f486ee7f19852610096  292867  Hitachi/sh4nlfzn.lib
6bdf484807fc8b6f5c2a15aa2d827f24e76b24aabe44dbe8a60923e8a4f81f16  292355  Hitachi/sh4nlfzz.lib
2a9934c1be70d5e3d264c19c62c93734d958be8435d71a65f965a2ec33ea7da6  222211  Hitachi/shinobi.lib
9adc90f531fa74c050755d91d6ffff6541e6794336f8af020dee075c1b297870  4864  Hitachi/snasm.obj
20a6b23945c623f4de981d20c3137ebd92aeca0651455c627cb9f4d139413395  45827  Hitachi/socket.lib
69f46e3a6fb09e8751d1ef4ce72beaded1ac6c74f7e46b2bb73ed7cacabc59ea  358915  Hitachi/sofdec.lib
33a08046a7d407558d7a67dde0d73b719a404982624dc9f95400135e69a6f266  416515  Hitachi/sofdecfx.lib
6374770f0c4899a2a172e5a64f5f3a7685e8ba0cd7deb9c0177f7fd5e85bf9ab  7775  Hitachi/strt1.obj
831d8de5b0bc4ac8807f5a7341e20564eda53ad0c02551e86de514cddb98f55f  1636  Hitachi/strt2.obj
03f52b902c936e0b2a90230fdc9ff32b7387c263d4e78cf7b57c23578900563e  9530  Hitachi/syscalls.obj
e1a64aec15c496dac16b30881f37982d5f257550c7882a1ef7eb7f419cb282c7  426  Hitachi/systemid.obj
71671693668c05477dd34d1319b5a916e37922ab9d9cbdd35d024e557057dff5  87299  Hitachi/tcp.lib
dcdcf7be07f4f45982a8ad675fe33282f70b9e91622c16bf6ab761cd0c95f9e6  373  Hitachi/toc.obj
7cbe237a8c5ccfa282645c11778081777e9b644b7989cbc006490a6cd5cbefde  11267  Hitachi/wave.lib
e662c04e4e7dacf58b59021b96832f083947c8f416a7491fe05352601d1dd610  79619  Hitachi/wavemail.lib
86b6fcea4d04e211f7a762edca549d64e62bd290bcd62dec32078905a8b559e0  1596  Hitachi/write.obj
8f95de0668b46c0a57f2ad5161b6214135f09c88dd5596e955b9468f18efc77b  130  Hitachi/zero.obj
1f0a0648b4a51ce49adbb951360e529ebd5460f4a2d26de74b2652389a0369ad  8779  Mwerks/aip.obj.elf
4c6a1e6030215ffc9d03484ec79056a6adf6e840dfd487c8025f79c5326d096e  101094  Mwerks/audio64.elf.lib
293e829a2a95ef1c3dd2594773f0c8a84cf5a0a2cfaf1089a784390dad30b15a  752  Mwerks/close.obj.elf
92c0828c3dee951b1ecd800c0668241bbc9aac187cbcd49e648b9a1f0cb3274b  113680  Mwerks/cri_adxs.elf.lib
c9a7e67276bba2317956dcccf6ed07bc968b51455a3b2746f6f1351e7bab3c22  4120  Mwerks/cri_fsel.elf.lib
cc611d2645b0f15ea3618293dc93df5f44903bc2632d3d7b741fe78d46a0f562  4180  Mwerks/cri_fsk2.elf.lib
e4185b275151e16e0ece9e55284ae3b3c0db7077152119a21723dc979afc8e82  10976  Mwerks/cri_san.elf.lib
a896a459997ce58de6b19c842175d012829b3459a537dea6f26f9361f35a3f93  13466  Mwerks/dclan.elf.lib
2a3025f6d576eb04f10b074907bf2cb23ee97dd73f49c7f86ca29a31d24d0ab8  10554  Mwerks/dmcast.elf.lib
d2f575e3f95426fcc55c76d957bb6168a9f2184a26052990c02de60da26cc473  3348  Mwerks/dns.elf.lib
87f7eb7b0fc9af0e3758a0d8379908c04dedb7850cd97e236b53d745a20be6e8  109325  Mwerks/duck_tm.elf.lib
16d2ba38c5308a3b1ce90214b9757b2cc874c2e652eb8b22d78ca8c219deadef  15088  Mwerks/ginsu.elf.lib
e143b473e51b164688fe91279d37f11281b3780ff5f6de7735bc37b71d2e8513  216172  Mwerks/kage.elf.lib
26aaeb121fd9ad48b969565f974ba6f64b8ff11db976908f44ba91ce72f20971  27286  Mwerks/kage_utd.elf.lib
5dd06ed44df70677f759f075e4f985f590fe08bbaba72ca5f9340952b1683ea5  401879  Mwerks/kamui2.elf.lib
22d63450fe4e9d39dc89643b2c12cdb18ea8eecfc2f4a6039715582a3e99eeb0  490519  Mwerks/kamui2_d.elf.lib
cd6546442320f934a1f5e0199878f678794c44ae9de41d5c6a15fd322f41a5c5  18594  Mwerks/kmutil.elf.lib
2254a2a4792b570db09fc98ca557a74aa70f5885b91e9f1e4e823b92dda55a08  18594  Mwerks/kmutil_d.elf.lib
5590df4ba4fe1e5b72de94c58aed545e5c62d22107c398fbe92e22143a678f5c  1312  Mwerks/lock.obj.elf
d2a997d8be50e30b4a804f4c48e322907f0caa16574c96695a43603acf44ec3d  692  Mwerks/lseek.obj.elf
5fe0fe35598c375894acd3aa00d30404eb4eb3bee5cf0a3198980c80bb10dd55  42108  Mwerks/mdmapi.elf.lib
9ef4e0f1321e396d47eb59d2b04b347edc5025db5aec3cdd87c83e9da8fa9f63  350248  Mwerks/modem.elf.lib
27b2aaff596707a1437433566330265d43c8316988c1c7562199c53e98bd5db5  42403  Mwerks/mp1a_l2.elf.lib
b3c49a343ce2d5b4cbafed5984365bdb29df8e060c75d120fb44f9ebc3592c74  5336  Mwerks/netuu.elf.lib
800dc577e6b388026646daa8df498c642496b9400c6507cbf9910932cfc87722  195290  Mwerks/nindows.elf.lib
f79192150aaed2898fafe1f2d4969736defe32104f50daca0756002e44d9858c  2159596  Mwerks/ninja.elf.lib
f85896389c8fd33eb665b5a842befc786cf6d74f94d7c7fbf10da8786b8d89fb  5148  Mwerks/nt_utl.elf.lib
52ed1c44daeca654036f1bf1c40d20499e362253e22b15189d1e93ea6560f6c0  1268  Mwerks/open.obj.elf
add9b5f3d77a7cd3da18c0329f821997cb919479711ef83d57fd9db35859519f  80224  Mwerks/ppp.elf.lib
f63e738dd74cb7f8349a2481c62418990e2c988dee915cfc360e4e174605f1e1  243048  Mwerks/pwnet.elf.lib
ab49a72d9bc6e217a33aaedf795e109bcea4ab26c1668f81dcc2940a096943b5  241452  Mwerks/pwnetd.elf.lib
fd9cd9a2ad1ba4c238ef805192c8ac6863f0f05530e64aab9774a6c364634df6  688  Mwerks/read.obj.elf
2ecd606279e2015ca32880ff97ed67fffe0a806bb6ff989e984242093df6c336  624  Mwerks/sg_are00.obj.elf
523d1fc5e3b0c8dee27af3bd4b989ec8a26127113e7f1166747ec2ad161000a7  624  Mwerks/sg_are01.obj.elf
d52d1796f13f1c512f916d2360ef2081354b846616ceb9e459e691ba6ab2fe1e  624  Mwerks/sg_are02.obj.elf
ace0203c27cbe034eb948abb0d91ec83dc48144d26021a59582e88d98101f12e  624  Mwerks/sg_are03.obj.elf
4494b659dc7284f317cf7864899b009a6af031f107391371b62a23018a9a95da  624  Mwerks/sg_are04.obj.elf
9201a85785d6e1c5152e2120e9d4331df8fd2945b9b0ae37cc9c9c42a12fc2b6  624  Mwerks/sg_are05.obj.elf
89f356cb8cbc59859c9285321d7399f3972d9b4ba08fc47ad3212ffd906dc791  624  Mwerks/sg_are06.obj.elf
716fa3b3fa8176ebe5b1a75037e0eef134c2dbf447af61e030cea5683eb4b763  624  Mwerks/sg_areec.obj.elf
78f478e5094a5812456c20ad7b7e042d06ca1f7fea60eb8daaf052930b0a6193  624  Mwerks/sg_arejp.obj.elf
2d3f1f9f027ffe2c42cd12793a70fc775e0910f5541dc8a062d52bb926237123  624  Mwerks/sg_areus.obj.elf
0e70205939c6e11472b34d651a96a8b86da37841a8e867ee68e1f629fd41f9a8  1244  Mwerks/sg_dpldr.elf.lib
33697102e8a846d4290d48a11b1f508b980cce1354d247d876dd14dd2f8ddfd5  10857  Mwerks/sg_ini.obj.elf
cbc6f6dc909cdb7232087df0ac040c8b57ac8cbd83485a45a8b7c1751ab02c81  115148  Mwerks/sg_mw.elf.lib
b739c341846933f4e93699a70a03b647c29d6f4c3d7988c131b9142ec8ec5dea  113652  Mwerks/sg_mwa64.elf.lib
ba581303d17d16bdb73c185d8510c91b1498e9f1920d2ca35fe700cddec81d54  111260  Mwerks/sg_mwk2.elf.lib
0b2f39337843ac2b7bede9cfaa71308a035df1116d18dc104dc67ac20ad902e4  109764  Mwerks/sg_mwk2a.elf.lib
0a2fd276f103e154014075891c8476dd2b4d877f5168b7637c62760b3e38e4b2  5556  Mwerks/sg_mwwav.elf.lib
e8078fd28dc99a0b2e868a960ed64f4ea6e20c252b2d140e0fcb35274b8ef311  288586  Mwerks/sg_sd.elf.lib
8e894258499a04bc34b33b2d413ac986f19e313bf1bb83babc1e161a59daf6bd  13925  Mwerks/sg_sec.obj.elf
6b23a7c2a76b883e66a88170cfa5d692bd706b5328e4cdb660d07e9347173acd  1124  Mwerks/sg_syDds.elf.lib
82d31f72918f3ae892cc93106b714aad7774c6ed94de89572d8b7dbf2eeb4973  403794  Mwerks/sh4nlfzn.elf.lib
e7329624b9a2f887aa1aa9a83beebc183058d35a9e30f423c69d46bb3aaae34b  403666  Mwerks/sh4nlfzz.elf.lib
261342bfdc95b764df27fa3ab7c3e25620b3cd6dda9b73564caff5f3d53a878d  247259  Mwerks/shinobi.elf.lib
c090441450da6a9f65a7af20533b16f5035f79add03e8f042ca2ba55a7a66500  1464  Mwerks/snasm.obj.elf
85e83db10d81fd51f8f3ef6e4b1c27b5fe61d1b7339d73c0fdef90913af71c31  51760  Mwerks/socket.elf.lib
59285d84618fdfc5f9a09e0aa19b46e5346a60aab77a52081749aacb5258af94  378008  Mwerks/sofdec.elf.lib
7f3b3607f69f24ae358af01ed98b31ec7ca7c72136ef73f5060d5a21b419b5c3  382290  Mwerks/sofdecfx.elf.lib
97d2118f9e8edc1026f74a6ceb629de5186331111ffee46158081c7d5f90c502  15284  Mwerks/strt1.obj.elf
2bb0ae9aecf6aadff1e4786c5d6303b6c7befcc544bf0b152085f82085ea4aa8  1812  Mwerks/strt2.obj.elf
9f67f7ad58f6e05d35813aa2d28cc391928cfa5b55f6fea42a867cddd316dc65  1928  Mwerks/syscalls.obj.elf
200d59c9700df1694ba6028c31e2e165d9c09224af7ffa8e49ae23ce8a03ce56  848  Mwerks/systemid.obj.elf
88a01a997de589d04874a621edb5cb66a187866224d5c33c24491bb7377bfbda  92374  Mwerks/tcp.elf.lib
8d6d5d86e523ec79af8b900f946d2b5b974730617b26327243aac39467979b33  1099  Mwerks/toc.obj.elf
8e33f07e2308746ef0d7810195b175b5c03131df990794a83fef7df1dec31939  9508  Mwerks/wave.elf.lib
4cd96fff3ebd5267441ae2453514abf9b3b9631f678bc242fdaa0e9ec7512af0  72304  Mwerks/waveMail.elf.lib
3fba80ae913ec1477edcc625b3438f9411d3cfd7e29cb07022c3a8cf55db500f  692  Mwerks/write.obj.elf
22cfaebd28655a63c6266530e4205c1175ef255ecea55c527dd2297c6b4079fd  588  Mwerks/zero.obj.elf
"""


def remote_path(local):
    variant, name = local.split("/", 1)
    return BASE + (name if variant == "Hitachi" else f"{variant}/{name}")


def main():
    args = sys.argv[1:]
    check = "--check" in args
    dest = Path(args[args.index("--dest") + 1]) if "--dest" in args else ROOT / "tools" / "external" / "katana-sdk-r10.1"
    bad = fetched = 0
    entries = [l.split() for l in MANIFEST.strip().splitlines()]
    for sha, size, local in entries:
        path = dest / local
        ok = path.is_file() and path.stat().st_size == int(size) and \
            hashlib.sha256(path.read_bytes()).hexdigest() == sha
        if ok:
            continue
        if check:
            print(f"missing or different: {local}")
            bad += 1
            continue
        url = RAW + COMMIT + "/" + urllib.parse.quote(remote_path(local))
        data = urllib.request.urlopen(url, timeout=60).read()
        if len(data) != int(size) or hashlib.sha256(data).hexdigest() != sha:
            print(f"checksum mismatch: {local}")
            bad += 1
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        fetched += 1
    print(f"{len(entries)} files, {fetched} downloaded, {bad} bad -> {dest}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
