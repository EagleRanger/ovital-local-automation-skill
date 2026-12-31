"""Local vector interchange regression; no application or network."""
import json,sys,tempfile,unittest,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from pyproj import Geod
from shapely.geometry import Polygon,Point,GeometryCollection,LineString
from shapely.geometry import mapping
from ovital import geometry as g,kml
K='<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
END='</Document></kml>'
P='<Placemark><Point><coordinates>119.3,26.1</coordinates></Point></Placemark>'
def folder(name,items):return '<Folder><name>'+name+'</name>'+items+'</Folder>'

class SourceExchange(unittest.TestCase):
    def test_duplicate_kmz_main_refused(self):
        with tempfile.TemporaryDirectory() as t:
            file=Path(t)/'ambiguous.kmz'
            with zipfile.ZipFile(file,'w') as z:
                z.writestr('doc.kml',K+P+END);z.writestr('DOC.KML',K+P+END)
            with self.assertRaisesRegex(ValueError,'ambiguous KMZ'):kml.read(file)

    def test_duplicate_full_folder_path_refused(self):
        with tempfile.TemporaryDirectory() as t:
            file=Path(t)/'same.kml';file.write_text(K+folder('same',P)+folder('same',P)+END,encoding='utf8')
            with self.assertRaisesRegex(ValueError,'duplicate KML folder path'):kml.read(file)

    def test_same_leaf_different_parent_roundtrip(self):
        with tempfile.TemporaryDirectory() as t:
            file=Path(t)/'different.kml';file.write_text(K+folder('one',folder('same',P))+folder('two',folder('same',P))+END,encoding='utf8')
            rows=kml.read(file);out=Path(t)/'out.kmz';kml.write(out,rows)
            self.assertEqual(kml.read(out),rows);self.assertEqual([r['path'] for r in rows],[['one','same'],['two','same']])

    def test_valid_main_with_other_subdocument_keeps_primary(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'normal.kmz'
            with zipfile.ZipFile(f,'w') as z:
                z.writestr('doc.kml',K+P+END);z.writestr('other.kml',K+P+P+END)
            self.assertEqual(len(kml.read(f)),1)

    def test_hole_boundary_not_outer_perimeter(self):
        polygon=Polygon([(119.30,26.10),(119.31,26.10),(119.31,26.11),(119.30,26.11)],
                        [[(119.302,26.102),(119.302,26.108),(119.308,26.108),(119.308,26.102)]])
        meter=Geod(ellps='WGS84');ex=meter.geometry_length(polygon.exterior);hole=meter.geometry_length(polygon.interiors[0])
        measure=g.measure(polygon,crs=4326)
        self.assertAlmostEqual(measure['geodesic_perimeter_m'],ex,places=5)
        self.assertAlmostEqual(measure['geodesic_hole_perimeter_m'],hole,places=5)
        self.assertAlmostEqual(measure['geodesic_polygon_boundary_m'],ex+hole,places=5)
        self.assertLess(measure['geodesic_area_m2'],g.measure(Polygon(polygon.exterior),crs=4326)['geodesic_area_m2'])
        self.assertNotIn('geodesic_polygon_boundary_m',g.measure(Polygon(polygon.exterior),crs=4326))

    def test_collection_polygon_boundary_excludes_lines(self):
        p=Polygon([(119.30,26.10),(119.31,26.10),(119.31,26.11),(119.30,26.11)],
                  [[(119.302,26.102),(119.302,26.108),(119.308,26.108),(119.308,26.102)]])
        mixed=GeometryCollection([p,LineString([(119.4,26.1),(119.5,26.2)])])
        a=g.measure(p,crs=4326);b=g.measure(mixed,crs=4326)
        self.assertAlmostEqual(a['geodesic_polygon_boundary_m'],b['geodesic_polygon_boundary_m'],places=5)

if __name__=='__main__':unittest.main()
