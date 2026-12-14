import flet as ft

# Universal Compatibility Layer for Flet 0.x and 1.x
# 1. Buttons
if not hasattr(ft, "ElevatedButton"):
    if hasattr(ft, "Button"):
        ft.ElevatedButton = ft.Button
    elif hasattr(ft, "FilledButton"):
        ft.ElevatedButton = ft.FilledButton

# 2. Chips
if not hasattr(ft, "ActionChip"):
    if hasattr(ft, "Chip"):
        ft.ActionChip = ft.Chip

# 3. Borders
if hasattr(ft, "Border") and not hasattr(ft.border, "all"):
    ft.border.all = ft.Border.all
    ft.border.only = ft.Border.only
    ft.border.symmetric = ft.Border.symmetric

# 4. Padding
if hasattr(ft, "Padding") and not hasattr(ft.padding, "all"):
    ft.padding.all = ft.Padding.all
    ft.padding.symmetric = ft.Padding.symmetric
    ft.padding.only = ft.Padding.only

# 5. Margin
if hasattr(ft, "Margin") and not hasattr(ft.margin, "all"):
    ft.margin.all = ft.Margin.all
    ft.margin.symmetric = ft.Margin.symmetric
    ft.margin.only = ft.Margin.only

# 6. Alignment
if hasattr(ft, "Alignment"):
    if not hasattr(ft.alignment, "center") and hasattr(ft.Alignment, "CENTER"):
        ft.alignment.center = ft.Alignment.CENTER
        ft.alignment.top_left = ft.Alignment.TOP_LEFT
        ft.alignment.top_right = ft.Alignment.TOP_RIGHT
        ft.alignment.top_center = ft.Alignment.TOP_CENTER
        ft.alignment.bottom_left = ft.Alignment.BOTTOM_LEFT
        ft.alignment.bottom_right = ft.Alignment.BOTTOM_RIGHT
        ft.alignment.bottom_center = ft.Alignment.BOTTOM_CENTER
        ft.alignment.center_left = ft.Alignment.CENTER_LEFT
        ft.alignment.center_right = ft.Alignment.CENTER_RIGHT
