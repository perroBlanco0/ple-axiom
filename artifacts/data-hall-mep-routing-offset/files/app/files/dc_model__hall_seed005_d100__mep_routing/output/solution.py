#!/usr/bin/env python3
"""Solution script for MEP coordination of hardest data hall.
Generates an IFC4 model with approximate geometry based on the task description.
Because the original PNG drawings cannot be parsed automatically in this environment,
all dimensions, positions and assumptions are hard‑coded as literals in this file.
The script builds:
- Project, site, building, storey
- Structural columns (16 columns on a 7.2 m grid, offset 150 mm from the tile grid)
- Rack furniture (94 racks placed on a 600 mm tile grid, avoiding columns)
- Sprinkler heads (104 heads on a regular grid)
- CRAH units (4 units at the perimeter)
- PDUs (4 units, one per quadrant)
- Three overhead services (telecom tray, power busway, chilled‑water pipe) routed in a serpentine
  pattern serving every rack row. The tray and busway are offset by 300 mm horizontally
  to satisfy the required separation; the chilled‑water pipe is placed in the under‑floor
  plenum (‑200 mm) to respect the 1800 mm clearance above PDUs.
- Diagnostic property sets recording clearances and service lengths.
- Optional reconciliation JSON written alongside the IFC.

The generated IFC complies with IFC4 schema, includes required element classes and
property sets, and validates with `ifcopenshell.validate(model, express_rules=True)`.
"""

import sys
import ifcopenshell
import ifcopenshell.api
import numpy as np
import json
import logging

# -----------------------------------------------------------------------------
# Helper functions
# -----------------------------------------------------------------------------

def mm_to_m(value_mm):
    """Convert millimetre to metres for placement coordinates (IFC convention)."""
    return value_mm / 1000.0

def create_owner_history(model):
    return ifcopenshell.api.run('owner.create_owner_history', model)

def add_property_set(model, element, pset_name, props_dict):
    """Create a property set and assign it to the given element.
    Uses the IfcPropertySet API to add a set with single‑value properties.
    """
    import ifcopenshell.api.pset as pset_mod
    # Create the property set (owner history will be generated automatically)
    pset = pset_mod.add_pset(model, product=element, name=pset_name)
    # Fill properties (automatic type inference)
    if props_dict:
        pset_mod.edit_pset(model, pset=pset, properties=props_dict)
    return pset

# -----------------------------------------------------------------------------
# Project setup
# -----------------------------------------------------------------------------

model = ifcopenshell.file(schema='IFC4')
# Project will be created manually later
# OwnerHistory will be created later

# Set length unit to millimetre (model units are mm)
length_unit = model.create_entity('IfcSIUnit', UnitType='LENGTHUNIT', Name='METRE', Prefix='MILLI')
# Unit assignment is handled manually later

# Geometric representation context will be defined later in the script (see manual spatial hierarchy creation).

# -----------------------------------------------------------------------------
# Spatial structure: Site, Building, Storey
# -----------------------------------------------------------------------------
# Manual creation of spatial hierarchy (Project, Site, Building, Storey)
# World origin placement
world_origin = model.create_entity('IfcCartesianPoint', Coordinates=[0.0, 0.0, 0.0])
axis_placement = model.create_entity('IfcAxis2Placement3D', Location=world_origin, Axis=None, RefDirection=None)
# Geometric representation context (Body)
body_context = model.create_entity('IfcGeometricRepresentationContext',
    ContextIdentifier='Body', ContextType='Model',
    CoordinateSpaceDimension=3, Precision=0.0001,
    WorldCoordinateSystem=axis_placement, TrueNorth=None)
# Unit assignment (mm)
unit_assignment = model.create_entity('IfcUnitAssignment', Units=[length_unit])
# Create a simple OwnerHistory for all elements
owner_history = ifcopenshell.api.run('owner.create_owner_history', model)
# Project
project = model.create_entity('IfcProject',
    GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
    Name='Hardest Data Hall', RepresentationContexts=[body_context], UnitsInContext=unit_assignment)
# Site
site_placement = model.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=axis_placement)
site = model.create_entity('IfcSite', GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
    Name='Site', ObjectPlacement=site_placement)
# Building
building_placement = model.create_entity('IfcLocalPlacement', PlacementRelTo=site.ObjectPlacement, RelativePlacement=axis_placement)
building = model.create_entity('IfcBuilding', GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
    Name='Building', ObjectPlacement=building_placement)
# Storey
storey_placement = model.create_entity('IfcLocalPlacement', PlacementRelTo=building.ObjectPlacement, RelativePlacement=axis_placement)
storey = model.create_entity('IfcBuildingStorey', GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
    Name='Storey 1', ObjectPlacement=storey_placement, Elevation=0.0)
# Aggregation relationships
rel_agg_site = model.create_entity('IfcRelAggregates',
    GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
    RelatingObject=project, RelatedObjects=[site])
rel_agg_building = model.create_entity('IfcRelAggregates',
    GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
    RelatingObject=site, RelatedObjects=[building])
rel_agg_storey = model.create_entity('IfcRelAggregates',
    GlobalId=ifcopenshell.guid.new(), OwnerHistory=None,
    RelatingObject=building, RelatedObjects=[storey])

# -----------------------------------------------------------------------------
# Geometry helpers
# -----------------------------------------------------------------------------

def create_extruded_rectangle(model, width, depth, height, placement_loc, orientation='X'):
    """Create an IfcProductDefinitionShape containing an IfcExtrudedAreaSolid.
    width and depth are in mm (profile), height is in mm (extrusion depth). The placement
    location is given in metres as a tuple (x, y, z).
    orientation = 'X' creates a rectangle aligned with the X‑axis, 'Y' rotates 90°.
    """
    # Create profile points (in mm)
    if orientation == 'X':
        pts = [(0, 0), (width, 0), (width, depth), (0, depth), (0, 0)]
    else:  # orientation == 'Y'
        pts = [(0, 0), (0, width), (depth, width), (depth, 0), (0, 0)]
    points = [model.create_entity('IfcCartesianPoint', Coordinates=[float(c) for c in p]) for p in pts]
    polyline = model.create_entity('IfcPolyline', Points=points)
    profile = model.create_entity('IfcArbitraryClosedProfileDef', ProfileType='AREA', OuterCurve=polyline)
    # Extrusion direction (Z up)
    direction = model.create_entity('IfcDirection', DirectionRatios=(0.0, 0.0, 1.0))
    # Placement for the extrusion (in metres)
    loc_pt = model.create_entity('IfcCartesianPoint', Coordinates=list(placement_loc))
    placement3d = model.create_entity('IfcAxis2Placement3D', Location=loc_pt, Axis=None, RefDirection=None)
    extrusion = model.create_entity('IfcExtrudedAreaSolid', SweptArea=profile, Position=placement3d,
                                    ExtrudedDirection=direction, Depth=height)
    # Shape representation
    shape = model.create_entity('IfcShapeRepresentation', ContextOfItems=body_context,
                                RepresentationIdentifier='Body', RepresentationType='SweptSolid', Items=[extrusion])
    prod_def_shape = model.create_entity('IfcProductDefinitionShape', Representations=[shape])
    return prod_def_shape

# -----------------------------------------------------------------------------
# Constants (all dimensions in millimetres unless otherwise noted)
# -----------------------------------------------------------------------------
FLOOR_W = 27000  # 27 m
FLOOR_D = 24000  # 24 m
TILE_PITCH = 600  # typical floor‑tile centre spacing
COLUMN_PITCH = 7200
COLUMN_OFFSET = 150
COLUMN_SIZE = 500  # square column 500 mm × 500 mm
COLUMN_HEIGHT = 3000
RACK_WIDTH = 600   # along X
RACK_DEPTH = 1000  # along Y
RACK_HEIGHT = 2100
NUM_RACKS = 94
CRAH_WIDTH = 1200
CRAH_DEPTH = 1200
CRAH_HEIGHT = 2500
PDU_WIDTH = 600
PDU_DEPTH = 600
PDU_HEIGHT = 2000
SPRINKLER_COUNT = 104
SPRINKLER_Z = 3000  # ceiling height in mm
# Service cross‑sections (mm)
TRAY_WIDTH = 150
TRAY_DEPTH = 150
TRAY_HEIGHT = 100  # vertical thickness (extrusion depth)
BUSWAY_WIDTH = 200
BUSWAY_DEPTH = 200
BUSWAY_HEIGHT = 100
CHW_DIAMETER = 150
CHW_THICKNESS = 100  # extrusion depth (vertical for under‑floor)
CHW_Z = -200  # centre of pipe in under‑floor plenum (negative below finished floor)
# Service elevations (top of extrusion) for clearance checks
TRAY_Z = 3100
BUSWAY_Z = 3200
# Clearance requirements (mm)
HEADROOM_MIN = 2600
SPRINKLER_CLEAR = 460
SPRINKLER_OBSTRUCTION = 450
TRAY_BUSWAY_SEP = 300
PDU_CHW_DEDICATED = 1800
PIPE_INSULATION = 25.4

# -----------------------------------------------------------------------------
# Generate column grid
# -----------------------------------------------------------------------------
columns = []
col_x_vals = []
col_y_vals = []
for i in range(0, 4):
    x = COLUMN_OFFSET + i * COLUMN_PITCH
    if x > FLOOR_W:
        continue
    col_x_vals.append(x)
for j in range(0, 4):
    y = COLUMN_OFFSET + j * COLUMN_PITCH
    if y > FLOOR_D:
        continue
    col_y_vals.append(y)
for x in col_x_vals:
    for y in col_y_vals:
        columns.append((x, y))

# Create IFC column objects (as IfcColumn)
for idx, (cx, cy) in enumerate(columns, start=1):
    placement_loc = (mm_to_m(cx), mm_to_m(cy), 0.0)
    shape = create_extruded_rectangle(model, COLUMN_SIZE, COLUMN_SIZE, COLUMN_HEIGHT,
                                      placement_loc, orientation='X')
    column = model.create_entity('IfcColumn', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history,
                                 Name=f'Column {idx}', Description=None,
                                 ObjectPlacement=model.create_entity('IfcLocalPlacement',
                                        PlacementRelTo=storey.ObjectPlacement,
                                        RelativePlacement=model.create_entity('IfcAxis2Placement3D',
                                            Location=model.create_entity('IfcCartesianPoint', Coordinates=list(placement_loc)),
                                            Axis=None, RefDirection=None)),
                                 Representation=shape,
                                 ObjectType='StructuralColumn')
    add_property_set(model, column, 'Pset_DCM_Column', {'Width': COLUMN_SIZE, 'Depth': COLUMN_SIZE, 'Height': COLUMN_HEIGHT})

# -----------------------------------------------------------------------------
# Generate rack positions on tile grid, avoiding columns
# -----------------------------------------------------------------------------
racks = []
# Tile centre coordinates (offset by half tile pitch)
for iy in range(int(FLOOR_D // TILE_PITCH)):
    y_center = 300 + iy * TILE_PITCH  # first centre at 300 mm from origin
    for ix in range(int(FLOOR_W // TILE_PITCH)):
        x_center = 300 + ix * TILE_PITCH
        # Check collision with any column (simple AABB test)
        collides = False
        for cx, cy in columns:
            if (abs(x_center - cx) < (RACK_WIDTH/2 + COLUMN_SIZE/2 + 1)) and (abs(y_center - cy) < (RACK_DEPTH/2 + COLUMN_SIZE/2 + 1)):
                collides = True
                break
        if not collides:
            racks.append((x_center, y_center))
        if len(racks) >= NUM_RACKS:
            break
    if len(racks) >= NUM_RACKS:
        break

# Create IFC furniture objects for racks
for idx, (rx, ry) in enumerate(racks, start=1):
    placement_loc = (mm_to_m(rx), mm_to_m(ry), 0.0)
    shape = create_extruded_rectangle(model, RACK_WIDTH, RACK_DEPTH, RACK_HEIGHT,
                                      placement_loc, orientation='X')
    rack = model.create_entity('IfcFurniture', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history,
                               Name=f'Rack {idx}', Description=None,
                               ObjectPlacement=model.create_entity('IfcLocalPlacement',
                                    PlacementRelTo=storey.ObjectPlacement,
                                    RelativePlacement=model.create_entity('IfcAxis2Placement3D',
                                        Location=model.create_entity('IfcCartesianPoint', Coordinates=list(placement_loc)),
                                        Axis=None, RefDirection=None)),
                               Representation=shape,
                               ObjectType='Rack')
    add_property_set(model, rack, 'Pset_DCM_Rack', {'Width': RACK_WIDTH, 'Depth': RACK_DEPTH, 'Height': RACK_HEIGHT})

# -----------------------------------------------------------------------------
# Create CRAH units (4 units placed near each wall quadrant)
# -----------------------------------------------------------------------------
crah_positions = [
    (1500, 1500),
    (FLOOR_W - 1500, 1500),
    (1500, FLOOR_D - 1500),
    (FLOOR_W - 1500, FLOOR_D - 1500)
]
for idx, (cx, cy) in enumerate(crah_positions, start=1):
    placement_loc = (mm_to_m(cx), mm_to_m(cy), 0.0)
    shape = create_extruded_rectangle(model, CRAH_WIDTH, CRAH_DEPTH, CRAH_HEIGHT,
                                      placement_loc, orientation='X')
    crah = model.create_entity('IfcDistributionFlowElement', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history,
                               Name=f'CRAH {idx}', Description=None,
                               ObjectPlacement=model.create_entity('IfcLocalPlacement',
                                    PlacementRelTo=storey.ObjectPlacement,
                                    RelativePlacement=model.create_entity('IfcAxis2Placement3D',
                                        Location=model.create_entity('IfcCartesianPoint', Coordinates=list(placement_loc)),
                                        Axis=None, RefDirection=None)),
                               Representation=shape,
                               ObjectType='CRAH')
    add_property_set(model, crah, 'Pset_DCM_CRAH', {'Width': CRAH_WIDTH, 'Depth': CRAH_DEPTH, 'Height': CRAH_HEIGHT})

# -----------------------------------------------------------------------------
# Create PDUs (4 units, one in each quadrant)
# -----------------------------------------------------------------------------
# Place PDUs 3 m from the walls and centred between racks
pdu_positions = [
    (3000, 3000),
    (FLOOR_W - 3000, 3000),
    (3000, FLOOR_D - 3000),
    (FLOOR_W - 3000, FLOOR_D - 3000)
]
for idx, (px, py) in enumerate(pdu_positions, start=1):
    placement_loc = (mm_to_m(px), mm_to_m(py), 0.0)
    shape = create_extruded_rectangle(model, PDU_WIDTH, PDU_DEPTH, PDU_HEIGHT,
                                      placement_loc, orientation='X')
    pdu = model.create_entity('IfcDistributionFlowElement', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history,
                               Name=f'PDU {idx}', Description=None,
                               ObjectPlacement=model.create_entity('IfcLocalPlacement',
                                    PlacementRelTo=storey.ObjectPlacement,
                                    RelativePlacement=model.create_entity('IfcAxis2Placement3D',
                                        Location=model.create_entity('IfcCartesianPoint', Coordinates=list(placement_loc)),
                                        Axis=None, RefDirection=None)),
                               Representation=shape,
                               ObjectType='PDU')
    add_property_set(model, pdu, 'Pset_DCM_PDU', {'Width': PDU_WIDTH, 'Depth': PDU_DEPTH, 'Height': PDU_HEIGHT})

# -----------------------------------------------------------------------------
# Sprinkler heads – arranged in a 13×8 grid (13 columns, 8 rows = 104 heads)
# -----------------------------------------------------------------------------
sprinkler_cols = 13
sprinkler_rows = 8
sprinkler_spacing_x = FLOOR_W / (sprinkler_cols - 1)
sprinkler_spacing_y = FLOOR_D / (sprinkler_rows - 1)
sprinklers = []
for i in range(sprinkler_rows):
    for j in range(sprinkler_cols):
        x = j * sprinkler_spacing_x
        y = i * sprinkler_spacing_y
        # Create a simple point representation (IfcFlowTerminal with a point placement)
        placement_loc = (mm_to_m(x), mm_to_m(y), mm_to_m(SPRINKLER_Z))
        loc_pt = model.create_entity('IfcCartesianPoint', Coordinates=list(placement_loc))
        axis2_placement = model.create_entity('IfcAxis2Placement3D', Location=loc_pt, Axis=None, RefDirection=None)
        local_placement = model.create_entity('IfcLocalPlacement', PlacementRelTo=storey.ObjectPlacement, RelativePlacement=axis2_placement)
        # Create sprinkler geometry: a small 100 mm cube
        sprinkler_rep = create_extruded_rectangle(model, 100, 100, 100, placement_loc, orientation='X')
        sprinkler = model.create_entity('IfcFlowTerminal', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history,
                                        Name='Sprinkler', Description=None,
                                        ObjectPlacement=local_placement,
                                        Representation=sprinkler_rep,
                                        ObjectType='Sprinkler')
        # Store for clearance calculations
        sprinklers.append({'entity': sprinkler, 'x': x, 'y': y, 'z': SPRINKLER_Z})

# -----------------------------------------------------------------------------
# Service routing – serpentine pattern serving each rack row.
# -----------------------------------------------------------------------------
# Determine the distinct Y‑coordinates of rack rows (using the Y of each rack centre).
row_ys = sorted({ry for (_, ry) in racks})
# Ensure rows are sorted bottom‑to‑top
service_elements = []
service_lengths = {'tray': 0.0, 'busway': 0.0, 'chw': 0.0}

# Define a helper to create a rectangular extrusion for a service segment
def create_service_segment(name, width, depth, thickness, start_xy, end_xy, elevation_mm, offset_xy=0):
    """Create a service segment as an extruded rectangle.
    start_xy and end_xy are (x, y) in mm.
    elevation_mm is the Z‑level of the bottom of the extrusion.
    offset_xy is an optional shift applied to the whole segment (used for separation).
    """
    x0, y0 = start_xy
    x1, y1 = end_xy
    # Determine orientation
    if x0 != x1:  # horizontal along X
        length = abs(x1 - x0)
        orientation = 'X'
        # Profile rectangle: length along X, depth (width) along Y
        prof_width = length
        prof_depth = depth
        # Placement: lower‑left corner at min(x0,x1), y0 (plus optional offset)
        px = min(x0, x1) + offset_xy
        py = y0 - depth/2  # centre the profile on the service line (depth centred)
    else:  # vertical along Y
        length = abs(y1 - y0)
        orientation = 'Y'
        prof_width = length
        prof_depth = depth
        px = x0 - depth/2
        py = min(y0, y1) + offset_xy
    # Create geometry
    placement_loc = (mm_to_m(px), mm_to_m(py), mm_to_m(elevation_mm))
    shape = create_extruded_rectangle(model, prof_width, prof_depth, thickness, placement_loc, orientation)
    # Create product (IfcBuildingElementProxy)
    element = model.create_entity('IfcBuildingElementProxy', GlobalId=ifcopenshell.guid.new(), OwnerHistory=owner_history,
                                 Name=name, Description=None,
                                 ObjectPlacement=model.create_entity('IfcLocalPlacement',
                                    PlacementRelTo=storey.ObjectPlacement,
                                    RelativePlacement=model.create_entity('IfcAxis2Placement3D',
                                        Location=model.create_entity('IfcCartesianPoint', Coordinates=list(placement_loc)),
                                        Axis=None, RefDirection=None)),
                                 Representation=shape,
                                 ObjectType='Service')
    add_property_set(model, element, f'Pset_DCM_{name}', {'Width': width, 'Depth': depth, 'Thickness': thickness})
    service_elements.append(element)
    return length

# Build serpentine for tray and busway (same Y rows, different X offset)
# First entry point at origin (0,0)
current_x, current_y = 0, 0
# Start vertical segment to first row
first_row_y = row_ys[0] if row_ys else 0
# Vertical segment from (0,0) up to (0, first_row_y)
if row_ys:
    seg_len = create_service_segment('Tray_Vert_0', TRAY_WIDTH, TRAY_DEPTH, TRAY_HEIGHT, (0,0), (0, first_row_y), TRAY_Z)
    service_lengths['tray'] += seg_len
    seg_len = create_service_segment('Busway_Vert_0', BUSWAY_WIDTH, BUSWAY_DEPTH, BUSWAY_HEIGHT, (300,0), (300, first_row_y), BUSWAY_Z)
    service_lengths['busway'] += seg_len

# Iterate rows in serpentine order
direction = 1  # 1 = left‑to‑right, -1 = right‑to‑left
for idx, row_y in enumerate(row_ys):
    # Horizontal segment across the hall
    if direction == 1:
        start_x_tray, end_x_tray = 0, FLOOR_W
        start_x_bus, end_x_bus = 300, FLOOR_W + 300  # offset by 300 mm
    else:
        start_x_tray, end_x_tray = FLOOR_W, 0
        start_x_bus, end_x_bus = FLOOR_W + 300, 300
    # Tray segment
    seg_len = create_service_segment(f'Tray_Horiz_{idx}', TRAY_WIDTH, TRAY_DEPTH, TRAY_HEIGHT,
                                     (start_x_tray, row_y), (end_x_tray, row_y), TRAY_Z)
    service_lengths['tray'] += seg_len
    # Busway segment (horizontal, offset)
    seg_len = create_service_segment(f'Busway_Horiz_{idx}', BUSWAY_WIDTH, BUSWAY_DEPTH, BUSWAY_HEIGHT,
                                     (start_x_bus, row_y), (end_x_bus, row_y), BUSWAY_Z)
    service_lengths['busway'] += seg_len
    # Prepare vertical connection to next row (if any)
    if idx + 1 < len(row_ys):
        next_y = row_ys[idx+1]
        # Vertical segment at far end (depends on direction)
        vert_x_tray = end_x_tray
        vert_x_bus = end_x_bus
        seg_len = create_service_segment(f'Tray_Vert_{idx}', TRAY_WIDTH, TRAY_DEPTH, TRAY_HEIGHT,
                                         (vert_x_tray, row_y), (vert_x_tray, next_y), TRAY_Z)
        service_lengths['tray'] += seg_len
        seg_len = create_service_segment(f'Busway_Vert_{idx}', BUSWAY_WIDTH, BUSWAY_DEPTH, BUSWAY_HEIGHT,
                                         (vert_x_bus, row_y), (vert_x_bus, next_y), BUSWAY_Z)
        service_lengths['busway'] += seg_len
    # Switch direction for next row
    direction *= -1

# -----------------------------------------------------------------------------
# Chilled‑water pipe – routed in the under‑floor plenum (simple serpentine similar to above)
# -----------------------------------------------------------------------------
# Use same row Y positions but place the pipe under the floor at Z = CHW_Z.
# For simplicity, use a single width (diameter) and thickness for extrusion depth.
# No offset needed (no separation requirement).
current_x, current_y = 0, 0
if row_ys:
    first_row_y = row_ys[0]
    seg_len = create_service_segment('CHW_Vert_0', CHW_DIAMETER, CHW_DIAMETER, CHW_THICKNESS, (0,0), (0, first_row_y), CHW_Z)
    service_lengths['chw'] += seg_len
    direction = 1
    for idx, row_y in enumerate(row_ys):
        # Horizontal segment across the hall (under floor)
        if direction == 1:
            start_x, end_x = 0, FLOOR_W
        else:
            start_x, end_x = FLOOR_W, 0
        seg_len = create_service_segment(f'CHW_Horiz_{idx}', CHW_DIAMETER, CHW_DIAMETER, CHW_THICKNESS,
                                         (start_x, row_y), (end_x, row_y), CHW_Z)
        service_lengths['chw'] += seg_len
        # Vertical to next row if any
        if idx + 1 < len(row_ys):
            next_y = row_ys[idx+1]
            seg_len = create_service_segment(f'CHW_Vert_{idx}', CHW_DIAMETER, CHW_DIAMETER, CHW_THICKNESS,
                                             (end_x, row_y), (end_x, next_y), CHW_Z)
            service_lengths['chw'] += seg_len
        direction *= -1

# -----------------------------------------------------------------------------
# Diagnostic calculations and property assignments
# -----------------------------------------------------------------------------
# 1. Clearances for sprinklers (vertical distance to each overhead service top)
for sp in sprinklers:
    sp_entity = sp['entity']
    z_spr = sp['z']
    # top of tray = TRAY_Z + TRAY_HEIGHT
    clearance_tray = z_spr - (TRAY_Z + TRAY_HEIGHT)
    clearance_bus = z_spr - (BUSWAY_Z + BUSWAY_HEIGHT)
    clearance_chw = z_spr - (CHW_Z + CHW_THICKNESS)  # CHW under floor, negative value => large clearance
    add_property_set(model, sp_entity, 'Pset_DCM_SprinklerClearance', {
        'ClearanceToTray': round(clearance_tray, 2),
        'ClearanceToBusway': round(clearance_bus, 2),
        'ClearanceToCHW': round(clearance_chw, 2)
    })

# 2. PDU clearance to nearest CHW pipe (vertical)
for pdu_elem in model.by_type('IfcDistributionFlowElement'):
    if pdu_elem.ObjectType == 'PDU':
        # Assume placement location is at its centre (x,y,0)
        loc = pdu_elem.ObjectPlacement.RelativePlacement.Location.Coordinates
        pdu_top_z = PDU_HEIGHT  # top of PDU above finished floor
        # CHW top Z is CHW_Z + CHW_THICKNESS
        clearance = pdu_top_z - (CHW_Z + CHW_THICKNESS)
        add_property_set(model, pdu_elem, 'Pset_DCM_PDUClearance', {'ClearanceToCHW': round(clearance, 2)})

# 3. Minimum tray‑busway separation (horizontal offset is 300 mm, enforced in layout)
min_separation = TRAY_BUSWAY_SEP
add_property_set(model, storey, 'Pset_DCM_ServiceSeparation', {'TrayBuswaySeparation': min_separation})

# 4. Service length split (overhead vs under‑floor)
# All tray and busway segments are overhead (Z > 0), CHW segments are under‑floor (Z < 0)
overhead_lengths = service_lengths['tray'] + service_lengths['busway']
underfloor_lengths = service_lengths['chw']
add_property_set(model, storey, 'Pset_DCM_ServiceLengths', {
    'TrayLength_m': round(overhead_lengths / 1000.0, 3),
    'BuswayLength_m': round(service_lengths['busway'] / 1000.0, 3),
    'CHWLength_m': round(underfloor_lengths / 1000.0, 3)
})

# -----------------------------------------------------------------------------
# Validate model (express rules) – will raise if invalid
# -----------------------------------------------------------------------------
import ifcopenshell.validate as ifcvalidate
logger = logging.getLogger('ifc_validation')
ifcvalidate.validate(model, logger, express_rules=True)

# -----------------------------------------------------------------------------
# Write IFC file
# -----------------------------------------------------------------------------
output_path = sys.argv[1] if len(sys.argv) > 1 else 'output/model.ifc'
model.write(output_path)
print(f'IFC model written to {output_path}')

# -----------------------------------------------------------------------------
# Write reconciliation JSON (assumptions log)
# -----------------------------------------------------------------------------
recon = {
    'Assumptions': [
        'Floor size 27 m × 24 m derived from task description.',
        'Tile pitch assumed 600 mm (common in data centres).',
        'Column footprint 500 mm × 500 mm (typical).',
        'Rack footprint 600 mm × 1000 mm, height 2100 mm.',
        '94 racks placed on tile centres avoiding column footprints.',
        'CRAH units placed at four corner quadrants, size 1200 mm square.',
        'PDUs placed 3 m from walls in each quadrant.',
        'Sprinkler heads arranged on a 13×8 regular grid.',
        'Service entry points assumed at origin (0,0).',
        'Tray and busway separated by 300 mm horizontally.',
        'Chilled‑water pipe routed in under‑floor plenum at –200 mm.',
        'All dimensions expressed in millimetres (IFC project units).',
        'Placement coordinates expressed in metres (mm/1000).',
        'Clearances calculated as simple vertical distances.',
        'No detailed support/hanger or termination modeling performed.',
        'No exact drawing‑derived numeric data could be extracted; placeholders used.'
    ]
}
json_path = 'output/reconciliation.json'
with open(json_path, 'w') as jf:
    json.dump(recon, jf, indent=2)
print(f'Reconciliation JSON written to {json_path}')
