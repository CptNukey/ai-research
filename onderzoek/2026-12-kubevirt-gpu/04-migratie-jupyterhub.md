# 4. Van JupyterHub naar VM's

Dit hoofdstuk is grotendeels eigen inschatting (**A**).

## Wat verandert

| | JupyterHub (containers) | KubeVirt-VM's |
|---|---|---|
| Isolatie | Gedeelde kernel | Eigen kernel per gebruiker |
| GPU-verdeling | MIG-slices | Hele GPU's (passthrough) of MIG-slices met [vGPU](05-gpu-delen-mig-vgpu.md) (licentie) |
| Starttijd | Seconden tot minuten | Langer: VM-boot en GPU-initialisatie |
| Omgeving | Container-image | VM-schijf (golden image) om te bouwen en patchen |
| Zelfbediening | Ingebouwd | Niet ingebouwd; aanvraagproces of eigen tooling |
| Ongebruikte sessies | Culler | Zelf regelen |
| Inloggen | SSO in JupyterHub | SSH, of een eigen webdienst in de VM achter SSO |
| Monitoring GPU | Vanaf de node | Passthrough: vanuit de VM; vGPU: ook vanaf de node |
| Beheerlast | Laag, bekend | Hoger: KubeVirt, CDI, images, extra upgrades |

Wil je dat onderzoekers Jupyter blijven gebruiken, dan kan JupyterLab in de golden image. Je moet dan zelf regelen hoe ze er veilig bij komen.

## Alternatieven

**A. JupyterHub houden en harden.** Geen root, restrictieve Pod Security, default-deny netwerk, geen service account token in gebruikerspods. Je houdt MIG en capaciteit. De isolatie is zwakker door de gedeelde kernel.

**B. Kata Containers met GPU passthrough.** De GPU Operator kent `sandboxWorkloads.mode: kata` [B14]. Gebruikerspods draaien dan in een lichte VM, en JupyterHub zou kunnen blijven. Dezelfde beperking op hele GPU's en op de node-modus. Niet verder onderzocht.

**C. Combinatie.** MIG en JupyterHub voor gewoon werk; een klein aantal GPU-VM's op een aparte node voor werk met gevoelige data of eigen systeemrechten. Vraagt twee GPU-nodes.

## Proefplan

| Stap | Klaar als |
|---|---|
| 1. Controles uit de [README](README.md#eerst-controleren) | NVLink, OS-versie en aantal gebruikers zijn bekend |
| 2. KubeVirt en CDI, VM zonder GPU | VM start vanaf golden image |
| 3. Rechten en netwerk | `can-i`-controles kloppen; verboden verbindingen falen |
| 4. Node naar VM-modus (voor slices: [hoofdstuk 5](05-gpu-delen-mig-vgpu.md#proef)) | GPU-resource zichtbaar op de node |
| 5. VM met 1 GPU | `nvidia-smi` en een CUDA-test werken |
| 6. Prestaties | Vergelijking met dezelfde test in een container |
| 7. GPU doorgeven | VM A stoppen, VM B starten; gedrag en restdata gecontroleerd |
| 8. Terugdraaien | Node weer in `container`-modus en inference werkt |

Stap 8 hoort bij de proef: je wilt de terugweg kennen voordat je hem nodig hebt.

## Vragen om vooraf te beantwoorden

1. Welk probleem lossen VM's op dat een geharde container niet oplost? Isolatie, eigen systeemrechten, of een eis van security of audit?
2. Hoe groot moet een slice zijn, en hoe lang mag een onderzoeker die bezet houden?
3. Wie bouwt en patcht de golden images?
4. Waar blijven data en notebooks als een VM wordt weggegooid?
