# Table Design Specifications for Figma

## Colors
- Background: `#0D1A20` (dark background)
- Table headers: `#CBD5E1` 
- Table data: `#E5E7EB`
- Borders: `#1F2937`
- Module title: `#E1A1A1`

## Typography
- Font Family: `Kode Mono`
- Header font size: `11px`
- Data font size: `12px`
- Line height: `1.15`

## Spacing
- Header padding: `8px`
- Cell padding: `6px 8px`
- Row height: `32px`
- Header height: `34px`

## Table Structure
- Border collapse: `collapse`
- Table layout: `fixed`
- Border bottom: `1px solid #1F2937`

## Column Widths
- Ticker: `7ch`
- Company: `22ch`
- Description: `24ch`
- Market Cap: `11ch`
- Price: `8ch`
- 1D Change: `9ch`
- 1Y Rev Growth: `9ch`
- 1Y Tot Return: `10ch`

## Component Structure
```
Table Container
├── Module Title (ORIGO)
├── Table Header Row
│   ├── Ticker
│   ├── Company
│   ├── Description
│   ├── Market Cap
│   ├── Price
│   ├── 1D
│   ├── 1Y Rev Growth
│   └── 1Y Tot Return
└── Table Body Rows
    └── Data Cells
```

## Interaction States
- Row hover: Subtle background change
- Company name hover: Launches info panel
- Positive values: `#22C55E`
- Negative values: `#EF4444`

## Notes for Figma
- Use Auto Layout for responsive behavior
- Set fixed widths for columns
- Apply text truncation with ellipsis
- Maintain monospace alignment

