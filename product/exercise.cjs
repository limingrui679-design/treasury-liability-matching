module.exports = async ({ click, choose, view, dl, A, rec }) => {
  let q = (await dl()).results;
  A.equal(q.jointBp.toFixed(5), "24.19526");
  A.equal(q.payments[2].shareBp.toFixed(5), "6.05096");
  A.equal(q.orders, 120);
  A(Math.abs(q.cost - q.dual) < 0.000001);
  await click("all", 0);
  q = (await dl()).results;
  A.equal(q.jointBp, 0);
  A.equal(q.extra, 0);
  await click("_tab", "allocate");
  await view("empty coalition");
  await click("_tab", "calendar");
  await click("y0", 7);
  await click("y1", 14);
  await click("y2", 30);
  q = (await dl()).results;
  A.equal(q.orders, 6);
  A.equal(q.coalitions, 8);
  A.equal(
    q.extraCents,
    q.payments.reduce((s, p) => s + p.shareCents, 0),
  );
  A(Math.abs(q.gap) < 0.00001);
  await choose("start", "2020-12-31");
  await click("_tab", "holdings");
  await click("leg", "old");
  await click("year", 4);
  await view("cash receipts");
  rec.benchmark = [24.19526, 6.05096];
};
