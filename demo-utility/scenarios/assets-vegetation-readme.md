## Table row (the vegetation part of the assets system; add its count to the assets row)

| assets (vegetation patrols) | /assets | Vegetation patrols of the overhead lines with the clearance measured on each span, the tree faults on each span, and the vegetation rules VG-1 to VG-6 | 4 (list_vegetation_patrols, get_vegetation_patrol, list_cutting_lists, save_cutting_list) |

## Things to know

- The read of a patrol measures each span against the bands of VG-1 to VG-6, counts the tree faults over the 24 months to the utility date (an earlier fault is listed and not counted), and ranks the spans for cutting: by band, then faults, then clearance, then customers behind.
- A span with no clearance measured is cannot be told and is not ranked.
- A cutting list is a draft; nothing raises a work order or books a crew.
