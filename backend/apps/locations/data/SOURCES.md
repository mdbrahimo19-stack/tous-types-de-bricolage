# Wilayas et communes d'Algérie : sources

`wilayas.csv` (69 wilayas) et `communes_geo.csv` (1 541 communes) suivent le découpage de la
loi n° 26-06 du 4 avril 2026 (Journal officiel n° 25 du 5 avril 2026).

- **Codes, noms, codes postaux** : [GeoAlgeria](https://github.com/yasserstudio/geoalgeria) 2.7.0,
  licence MIT (texte ci-dessous). Codes communes : ONS ; codes postaux : Algérie Poste.
- **Positions GPS** : GeoAlgeria et Wikidata (CC0). Une partie provient d'OpenStreetMap :
  **© les contributeurs d'OpenStreetMap**. Le fichier `communes_geo.csv` est donc proposé sous
  licence [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- **Orthographe** de certains noms : Wikidata (CC0).

Chaque position a été contrôlée : elle est à l'intérieur du contour de sa commune.

Colonnes de `communes_geo.csv` : `code_ons` (identifiant stable), `wilaya` (actuelle, sur 69),
`wilaya_48` (ancienne wilaya, pour retrouver les communes déjà en base), `commune`, `name_ar`,
`postal_code` (vide si inconnu), `lat`, `lng`.

Chargement : `python manage.py load_commune_geo` (peut être relancé sans risque).

## Licence MIT de GeoAlgeria

Copyright (c) 2025-2026 Yasser's studio (https://yasser.studio)

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and
associated documentation files (the "Software"), to deal in the Software without restriction,
including without limitation the rights to use, copy, modify, merge, publish, distribute,
sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or
substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT
NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT
OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
