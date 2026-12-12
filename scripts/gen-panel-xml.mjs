// Generate the Mu-Silicium UEFI Panel XML for the warsaw (REDMI K100) P12X panel
// from the vendor dtbo, following the schema of upstream tools/dts2panelxml.py.
//
// Kernel 6.x DSI command blob: [type][vc][dsc][eos][delay_lo][delay_hi][len][data...]
// (delay = LE 16-bit at offsets 4-5, len = 1 byte at offset 6) — verified against
// upstream hackios-redmi-k90-annibale tools/dts2panelxml.py and the warsaw off-command.
//
// usage: node gen-panel-xml.mjs [dtbPath] [outPath]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const repo = path.resolve(here, '../..');
const dtbPath = process.argv[2] ?? path.join(repo, 'athens-port/intel/warsaw_dtbo_0.dtb');
const outPath = process.argv[3] ?? path.join(repo, 'athens-port/ci-upload/panel/warsaw-p12x.xml');

const PANEL_KEY = 'qcom,mdss_dsi_p12x_42_02_0a_dsc_cmd';
const TIMING = 'timing@1'; // 120 Hz — mirrors the K90 UEFI choice
const PANEL_NAME = 'xiaomi p12x 42 02 0a';

// ---- minimal FDT (ver >= 17) walker ---------------------------------------
const buf = fs.readFileSync(dtbPath);
const u32 = (o) => buf.readUInt32BE(o);
if (u32(0) !== 0xd00dfeed) throw new Error('not a DTB');
const offStruct = u32(8), offStrings = u32(12);
const str = (off) => buf.slice(offStrings + off, buf.indexOf(0, offStrings + off)).toString('latin1');

const FDT_BEGIN_NODE = 1, FDT_END_NODE = 2, FDT_PROP = 3, FDT_END = 9;
let p = offStruct;
const stack = [];
/** node path -> { props: Map(name -> Buffer), children: Set(name) } */
const nodes = new Map();
let current = null;
while (true) {
  const tok = u32(p); p += 4;
  if (tok === FDT_BEGIN_NODE) {
    const end = buf.indexOf(0, p);
    const name = buf.slice(p, end).toString('latin1') || '/';
    p = (end + 1 + 3) & ~3;
    stack.push(name);
    const nodePath = stack.join('/');
    current = { props: new Map(), children: new Set() };
    nodes.set(nodePath, current);
    if (stack.length >= 2) nodes.get(stack.slice(0, -1).join('/'))?.children.add(name);
  } else if (tok === FDT_END_NODE) {
    stack.pop();
  } else if (tok === FDT_PROP) {
    const len = u32(p), nameoff = u32(p + 4); p += 8;
    const val = buf.subarray(p, p + len);
    p = (p + len + 3) & ~3;
    current.props.set(str(nameoff), val);
  } else if (tok === FDT_END) break;
}

// ---- locate the panel timing node ------------------------------------------
const panelPath = [...nodes.keys()].find((k) => k.includes(PANEL_KEY) && k.endsWith(`/qcom,mdss-dsi-display-timings/${TIMING}`));
if (!panelPath) throw new Error(`panel timing node not found: ${PANEL_KEY}/${TIMING}`);
const node = nodes.get(panelPath);
const num = (name) => {
  const v = node.props.get(name);
  if (!v || v.length !== 4) throw new Error(`missing/odd prop ${name} (${v ? v.length + 'B' : 'absent'})`);
  return v.readUInt32BE(0);
};
const bytesOf = (name) => {
  const v = node.props.get(name);
  if (!v) throw new Error(`missing prop ${name}`);
  return Buffer.from(v);
};

const w = num('qcom,mdss-dsi-panel-width');
const h = num('qcom,mdss-dsi-panel-height');
const hfp = num('qcom,mdss-dsi-h-front-porch'), hbp = num('qcom,mdss-dsi-h-back-porch'), hpw = num('qcom,mdss-dsi-h-pulse-width');
const vfp = num('qcom,mdss-dsi-v-front-porch'), vbp = num('qcom,mdss-dsi-v-back-porch'), vpw = num('qcom,mdss-dsi-v-pulse-width');
const fps = num('qcom,mdss-dsi-panel-framerate');
const clk = num('qcom,mdss-dsi-panel-clockrate');
const dscW = num('qcom,mdss-dsc-slice-width'), dscH = num('qcom,mdss-dsc-slice-height');
const dscVer = num('qcom,mdss-dsc-version');
const lanes = 4; // SM8750 panels are 4-lane (same default as upstream dts2panelxml.py)

// ---- parse the on-command blob (7-byte header, whole file must be consumed) --
const blob = bytesOf('qcom,mdss-dsi-on-command');
const cmds = [];
let o = 0;
while (o < blob.length) {
  if (o + 7 > blob.length) throw new Error(`truncated header @${o}: only ${blob.length - o} bytes left`);
  const type = blob[o], delay = blob[o + 4] | (blob[o + 5] << 8), len = blob[o + 6];
  const data = blob.subarray(o + 7, o + 7 + len);
  if (data.length < len) throw new Error(`truncated payload @${o}: len=${len}`);
  if (!type) throw new Error(`zero type @${o}`);
  cmds.push({ type, delay, data });
  o += 7 + len;
}
if (o !== blob.length) throw new Error(`format error: consumed ${o} of ${blob.length} bytes`);
const lines = cmds.map(({ type, delay, data }) => {
  let line = ` ${type.toString(16).padStart(2, '0').toUpperCase()} ${[...data].map((b) => b.toString(16).padStart(2, '0').toUpperCase()).join(' ')}`;
  if (delay) line += ` ${delay}`;
  return line;
});

// ---- emit the XML (dts2panelxml.py schema, matches the K90 RawFiles XML) ------
const refresh = fps << 16;
const xml = `<?xml version='1.0' encoding='utf-8'?>
<PanelName>${PANEL_NAME}</PanelName>
<PanelDescription>${PANEL_NAME} dsc cmd panel (${w}*${h} dsi-timing, from the device tree of the phone)</PanelDescription>
<Group id='Active Timing'>
 <HorizontalActive>${w}</HorizontalActive>
 <HorizontalFrontPorch>${hfp}</HorizontalFrontPorch>
 <HorizontalBackPorch>${hbp}</HorizontalBackPorch>
 <HorizontalSyncPulse>${hpw}</HorizontalSyncPulse>
 <HorizontalSyncSkew>0</HorizontalSyncSkew>
 <HorizontalLeftBorder>0</HorizontalLeftBorder>
 <HorizontalRightBorder>0</HorizontalRightBorder>
 <VerticalActive>${h}</VerticalActive>
 <VerticalFrontPorch>${vfp}</VerticalFrontPorch>
 <VerticalBackPorch>${vbp}</VerticalBackPorch>
 <VerticalSyncPulse>${vpw}</VerticalSyncPulse>
 <VerticalSyncSkew>0</VerticalSyncSkew>
 <VerticalTopBorder>0</VerticalTopBorder>
 <VerticalBottomBorder>0</VerticalBottomBorder>
 <InvertDataPolarity>False</InvertDataPolarity>
 <InvertVsyncPolairty>False</InvertVsyncPolairty>
 <InvertHsyncPolarity>False</InvertHsyncPolarity>
 <BorderColor>0x0</BorderColor>
</Group>
<Group id='Display Interface'>
 <InterfaceType>9</InterfaceType>
 <InterfaceColorFormat>3</InterfaceColorFormat>
</Group>
<Group id='DSI Interface'>
 <DSIBitClockFrequency>${clk}</DSIBitClockFrequency>
 <DSIChannelId>2</DSIChannelId>
 <DSIVirtualId>0</DSIVirtualId>
 <DSIColorFormat>36</DSIColorFormat>
 <DSITrafficMode>1</DSITrafficMode>
 <DSILanes>${lanes}</DSILanes>
 <DSIRefreshRate>0x${refresh.toString(16)}</DSIRefreshRate>
 <DSISSCConfig>0</DSISSCConfig>
 <DSICmdSwapInterface>False</DSICmdSwapInterface>
 <DSICmdUsingTrigger>False</DSICmdUsingTrigger>
 <DSIEnableAutoRefresh>True</DSIEnableAutoRefresh>
 <DSIAutoRefreshFrameNumDiv>1</DSIAutoRefreshFrameNumDiv>
 <DSITECheckEnable>True</DSITECheckEnable>
 <DSITEUsingDedicatedTEPin>True</DSITEUsingDedicatedTEPin>
 <DSITEvSyncStartPos>${h}</DSITEvSyncStartPos>
 <DSITEvSyncInitVal>${h}</DSITEvSyncInitVal>
 <DSITEvSyncSelect>0</DSITEvSyncSelect>
 <DSIDSCEnable>True</DSIDSCEnable>
 <DSIDSCMajor>${dscVer >> 4}</DSIDSCMajor>
 <DSIDSCMinor>${dscVer & 0xf}</DSIDSCMinor>
 <DSIDSCScr>0</DSIDSCScr>
 <DSIDSCProfileID>0x0</DSIDSCProfileID>
 <DSIDSCSliceWidth>${dscW}</DSIDSCSliceWidth>
 <DSIDSCSliceHeight>${dscH}</DSIDSCSliceHeight>
 <DSIControllerMapping>
  00
 </DSIControllerMapping>
 <DSILP11AtInit>True</DSILP11AtInit>
</Group>
<DSIInitSequence>
${lines.join('\n')}
</DSIInitSequence>
`;

fs.mkdirSync(path.dirname(outPath), { recursive: true });
fs.writeFileSync(outPath, xml);

// ---- report ------------------------------------------------------------------
console.log(`${outPath}: ${w}x${h} @${fps}Hz clk=${clk} lanes=${lanes} dsc=${dscVer >> 4}.${dscVer & 0xf} slice=${dscW}x${dscH}`);
console.log(`init_cmds=${cmds.length} consumed=${o}/${blob.length}`);
const show = (c) => `type ${c.type.toString(16).padStart(2, '0')} wait=${c.delay} data=[${[...c.data].map((b) => b.toString(16).padStart(2, '0')).join(' ')}]`;
console.log(`first: ${show(cmds[0])}`);
console.log(`second: ${show(cmds[1])}`);
console.log(`last: ${show(cmds[cmds.length - 1])}`);
