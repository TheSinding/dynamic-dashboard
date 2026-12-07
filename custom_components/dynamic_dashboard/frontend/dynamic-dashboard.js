// node_modules/@lit/reactive-element/css-tag.js
var e = globalThis, t = e.ShadowRoot && (e.ShadyCSS === void 0 || e.ShadyCSS.nativeShadow) && "adoptedStyleSheets" in Document.prototype && "replace" in CSSStyleSheet.prototype, n = Symbol(), r = /* @__PURE__ */ new WeakMap(), i = class {
	constructor(e, t, r) {
		if (this._$cssResult$ = !0, r !== n) throw Error("CSSResult is not constructable. Use `unsafeCSS` or `css` instead.");
		this.cssText = e, this.t = t;
	}
	get styleSheet() {
		let e = this.o, n = this.t;
		if (t && e === void 0) {
			let t = n !== void 0 && n.length === 1;
			t && (e = r.get(n)), e === void 0 && ((this.o = e = new CSSStyleSheet()).replaceSync(this.cssText), t && r.set(n, e));
		}
		return e;
	}
	toString() {
		return this.cssText;
	}
}, a = (e) => new i(typeof e == "string" ? e : e + "", void 0, n), o = (e, ...t) => new i(e.length === 1 ? e[0] : t.reduce((t, n, r) => t + ((e) => {
	if (!0 === e._$cssResult$) return e.cssText;
	if (typeof e == "number") return e;
	throw Error("Value passed to 'css' function must be a 'css' function result: " + e + ". Use 'unsafeCSS' to pass non-literal values, but take care to ensure page security.");
})(n) + e[r + 1], e[0]), e, n), s = (n, r) => {
	if (t) n.adoptedStyleSheets = r.map((e) => e instanceof CSSStyleSheet ? e : e.styleSheet);
	else for (let t of r) {
		let r = document.createElement("style"), i = e.litNonce;
		i !== void 0 && r.setAttribute("nonce", i), r.textContent = t.cssText, n.appendChild(r);
	}
}, c = t ? (e) => e : (e) => e instanceof CSSStyleSheet ? ((e) => {
	let t = "";
	for (let n of e.cssRules) t += n.cssText;
	return a(t);
})(e) : e, { is: l, defineProperty: u, getOwnPropertyDescriptor: d, getOwnPropertyNames: f, getOwnPropertySymbols: ee, getPrototypeOf: p } = Object, m = globalThis, h = m.trustedTypes, g = h ? h.emptyScript : "", _ = m.reactiveElementPolyfillSupport, v = (e, t) => e, y = {
	toAttribute(e, t) {
		switch (t) {
			case Boolean:
				e = e ? g : null;
				break;
			case Object:
			case Array: e = e == null ? e : JSON.stringify(e);
		}
		return e;
	},
	fromAttribute(e, t) {
		let n = e;
		switch (t) {
			case Boolean:
				n = e !== null;
				break;
			case Number:
				n = e === null ? null : Number(e);
				break;
			case Object:
			case Array: try {
				n = JSON.parse(e);
			} catch {
				n = null;
			}
		}
		return n;
	}
}, b = (e, t) => !l(e, t), te = {
	attribute: !0,
	type: String,
	converter: y,
	reflect: !1,
	useDefault: !1,
	hasChanged: b
};
Symbol.metadata ??= Symbol("metadata"), m.litPropertyMetadata ??= /* @__PURE__ */ new WeakMap();
var x = class extends HTMLElement {
	static addInitializer(e) {
		this._$Ei(), (this.l ??= []).push(e);
	}
	static get observedAttributes() {
		return this.finalize(), this._$Eh && [...this._$Eh.keys()];
	}
	static createProperty(e, t = te) {
		if (t.state && (t.attribute = !1), this._$Ei(), this.prototype.hasOwnProperty(e) && ((t = Object.create(t)).wrapped = !0), this.elementProperties.set(e, t), !t.noAccessor) {
			let n = Symbol(), r = this.getPropertyDescriptor(e, n, t);
			r !== void 0 && u(this.prototype, e, r);
		}
	}
	static getPropertyDescriptor(e, t, n) {
		let { get: r, set: i } = d(this.prototype, e) ?? {
			get() {
				return this[t];
			},
			set(e) {
				this[t] = e;
			}
		};
		return {
			get: r,
			set(t) {
				let a = r?.call(this);
				i?.call(this, t), this.requestUpdate(e, a, n);
			},
			configurable: !0,
			enumerable: !0
		};
	}
	static getPropertyOptions(e) {
		return this.elementProperties.get(e) ?? te;
	}
	static _$Ei() {
		if (this.hasOwnProperty(v("elementProperties"))) return;
		let e = p(this);
		e.finalize(), e.l !== void 0 && (this.l = [...e.l]), this.elementProperties = new Map(e.elementProperties);
	}
	static finalize() {
		if (this.hasOwnProperty(v("finalized"))) return;
		if (this.finalized = !0, this._$Ei(), this.hasOwnProperty(v("properties"))) {
			let e = this.properties, t = [...f(e), ...ee(e)];
			for (let n of t) this.createProperty(n, e[n]);
		}
		let e = this[Symbol.metadata];
		if (e !== null) {
			let t = litPropertyMetadata.get(e);
			if (t !== void 0) for (let [e, n] of t) this.elementProperties.set(e, n);
		}
		this._$Eh = /* @__PURE__ */ new Map();
		for (let [e, t] of this.elementProperties) {
			let n = this._$Eu(e, t);
			n !== void 0 && this._$Eh.set(n, e);
		}
		this.elementStyles = this.finalizeStyles(this.styles);
	}
	static finalizeStyles(e) {
		let t = [];
		if (Array.isArray(e)) {
			let n = new Set(e.flat(1 / 0).reverse());
			for (let e of n) t.unshift(c(e));
		} else e !== void 0 && t.push(c(e));
		return t;
	}
	static _$Eu(e, t) {
		let n = t.attribute;
		return !1 === n ? void 0 : typeof n == "string" ? n : typeof e == "string" ? e.toLowerCase() : void 0;
	}
	constructor() {
		super(), this._$Ep = void 0, this.isUpdatePending = !1, this.hasUpdated = !1, this._$Em = null, this._$Ev();
	}
	_$Ev() {
		this._$ES = new Promise((e) => this.enableUpdating = e), this._$AL = /* @__PURE__ */ new Map(), this._$E_(), this.requestUpdate(), this.constructor.l?.forEach((e) => e(this));
	}
	addController(e) {
		(this._$EO ??= /* @__PURE__ */ new Set()).add(e), this.renderRoot !== void 0 && this.isConnected && e.hostConnected?.();
	}
	removeController(e) {
		this._$EO?.delete(e);
	}
	_$E_() {
		let e = /* @__PURE__ */ new Map(), t = this.constructor.elementProperties;
		for (let n of t.keys()) this.hasOwnProperty(n) && (e.set(n, this[n]), delete this[n]);
		e.size > 0 && (this._$Ep = e);
	}
	createRenderRoot() {
		let e = this.shadowRoot ?? this.attachShadow(this.constructor.shadowRootOptions);
		return s(e, this.constructor.elementStyles), e;
	}
	connectedCallback() {
		this.renderRoot ??= this.createRenderRoot(), this.enableUpdating(!0), this._$EO?.forEach((e) => e.hostConnected?.());
	}
	enableUpdating(e) {}
	disconnectedCallback() {
		this._$EO?.forEach((e) => e.hostDisconnected?.());
	}
	attributeChangedCallback(e, t, n) {
		this._$AK(e, n);
	}
	_$ET(e, t) {
		let n = this.constructor.elementProperties.get(e), r = this.constructor._$Eu(e, n);
		if (r !== void 0 && !0 === n.reflect) {
			let i = (n.converter?.toAttribute === void 0 ? y : n.converter).toAttribute(t, n.type);
			this._$Em = e, i == null ? this.removeAttribute(r) : this.setAttribute(r, i), this._$Em = null;
		}
	}
	_$AK(e, t) {
		let n = this.constructor, r = n._$Eh.get(e);
		if (r !== void 0 && this._$Em !== r) {
			let e = n.getPropertyOptions(r), i = typeof e.converter == "function" ? { fromAttribute: e.converter } : e.converter?.fromAttribute === void 0 ? y : e.converter;
			this._$Em = r;
			let a = i.fromAttribute(t, e.type);
			this[r] = a ?? this._$Ej?.get(r) ?? a, this._$Em = null;
		}
	}
	requestUpdate(e, t, n, r = !1, i) {
		if (e !== void 0) {
			let a = this.constructor;
			if (!1 === r && (i = this[e]), n ??= a.getPropertyOptions(e), !((n.hasChanged ?? b)(i, t) || n.useDefault && n.reflect && i === this._$Ej?.get(e) && !this.hasAttribute(a._$Eu(e, n)))) return;
			this.C(e, t, n);
		}
		!1 === this.isUpdatePending && (this._$ES = this._$EP());
	}
	C(e, t, { useDefault: n, reflect: r, wrapped: i }, a) {
		n && !(this._$Ej ??= /* @__PURE__ */ new Map()).has(e) && (this._$Ej.set(e, a ?? t ?? this[e]), !0 !== i || a !== void 0) || (this._$AL.has(e) || (this.hasUpdated || n || (t = void 0), this._$AL.set(e, t)), !0 === r && this._$Em !== e && (this._$Eq ??= /* @__PURE__ */ new Set()).add(e));
	}
	async _$EP() {
		this.isUpdatePending = !0;
		try {
			await this._$ES;
		} catch (e) {
			Promise.reject(e);
		}
		let e = this.scheduleUpdate();
		return e != null && await e, !this.isUpdatePending;
	}
	scheduleUpdate() {
		return this.performUpdate();
	}
	performUpdate() {
		if (!this.isUpdatePending) return;
		if (!this.hasUpdated) {
			if (this.renderRoot ??= this.createRenderRoot(), this._$Ep) {
				for (let [e, t] of this._$Ep) this[e] = t;
				this._$Ep = void 0;
			}
			let e = this.constructor.elementProperties;
			if (e.size > 0) for (let [t, n] of e) {
				let { wrapped: e } = n, r = this[t];
				!0 !== e || this._$AL.has(t) || r === void 0 || this.C(t, void 0, n, r);
			}
		}
		let e = !1, t = this._$AL;
		try {
			e = this.shouldUpdate(t), e ? (this.willUpdate(t), this._$EO?.forEach((e) => e.hostUpdate?.()), this.update(t)) : this._$EM();
		} catch (t) {
			throw e = !1, this._$EM(), t;
		}
		e && this._$AE(t);
	}
	willUpdate(e) {}
	_$AE(e) {
		this._$EO?.forEach((e) => e.hostUpdated?.()), this.hasUpdated || (this.hasUpdated = !0, this.firstUpdated(e)), this.updated(e);
	}
	_$EM() {
		this._$AL = /* @__PURE__ */ new Map(), this.isUpdatePending = !1;
	}
	get updateComplete() {
		return this.getUpdateComplete();
	}
	getUpdateComplete() {
		return this._$ES;
	}
	shouldUpdate(e) {
		return !0;
	}
	update(e) {
		this._$Eq &&= this._$Eq.forEach((e) => this._$ET(e, this[e])), this._$EM();
	}
	updated(e) {}
	firstUpdated(e) {}
};
x.elementStyles = [], x.shadowRootOptions = { mode: "open" }, x[v("elementProperties")] = /* @__PURE__ */ new Map(), x[v("finalized")] = /* @__PURE__ */ new Map(), _?.({ ReactiveElement: x }), (m.reactiveElementVersions ??= []).push("2.1.2");
// node_modules/lit-html/lit-html.js
var S = globalThis, C = (e) => e, w = S.trustedTypes, ne = w ? w.createPolicy("lit-html", { createHTML: (e) => e }) : void 0, re = "$lit$", T = `lit$${Math.random().toFixed(9).slice(2)}$`, ie = "?" + T, ae = `<${ie}>`, E = document, D = () => E.createComment(""), O = (e) => e === null || typeof e != "object" && typeof e != "function", k = Array.isArray, oe = (e) => k(e) || typeof e?.[Symbol.iterator] == "function", A = "[ 	\n\f\r]", j = /<(?:(!--|\/[^a-zA-Z])|(\/?[a-zA-Z][^>\s]*)|(\/?$))/g, se = /-->/g, ce = />/g, M = RegExp(`>|${A}(?:([^\\s"'>=/]+)(${A}*=${A}*(?:[^ \t\n\f\r"'\`<>=]|("|')|))|$)`, "g"), le = /'/g, ue = /"/g, de = /^(?:script|style|textarea|title)$/i, N = ((e) => (t, ...n) => ({
	_$litType$: e,
	strings: t,
	values: n
}))(1), P = Symbol.for("lit-noChange"), F = Symbol.for("lit-nothing"), fe = /* @__PURE__ */ new WeakMap(), I = E.createTreeWalker(E, 129);
function pe(e, t) {
	if (!k(e) || !e.hasOwnProperty("raw")) throw Error("invalid template strings array");
	return ne === void 0 ? t : ne.createHTML(t);
}
var me = (e, t) => {
	let n = e.length - 1, r = [], i, a = t === 2 ? "<svg>" : t === 3 ? "<math>" : "", o = j;
	for (let t = 0; t < n; t++) {
		let n = e[t], s, c, l = -1, u = 0;
		for (; u < n.length && (o.lastIndex = u, c = o.exec(n), c !== null);) u = o.lastIndex, o === j ? c[1] === "!--" ? o = se : c[1] === void 0 ? c[2] === void 0 ? c[3] !== void 0 && (o = M) : (de.test(c[2]) && (i = RegExp("</" + c[2], "g")), o = M) : o = ce : o === M ? c[0] === ">" ? (o = i ?? j, l = -1) : c[1] === void 0 ? l = -2 : (l = o.lastIndex - c[2].length, s = c[1], o = c[3] === void 0 ? M : c[3] === "\"" ? ue : le) : o === ue || o === le ? o = M : o === se || o === ce ? o = j : (o = M, i = void 0);
		let d = o === M && e[t + 1].startsWith("/>") ? " " : "";
		a += o === j ? n + ae : l >= 0 ? (r.push(s), n.slice(0, l) + re + n.slice(l) + T + d) : n + T + (l === -2 ? t : d);
	}
	return [pe(e, a + (e[n] || "<?>") + (t === 2 ? "</svg>" : t === 3 ? "</math>" : "")), r];
}, L = class e {
	constructor({ strings: t, _$litType$: n }, r) {
		let i;
		this.parts = [];
		let a = 0, o = 0, s = t.length - 1, c = this.parts, [l, u] = me(t, n);
		if (this.el = e.createElement(l, r), I.currentNode = this.el.content, n === 2 || n === 3) {
			let e = this.el.content.firstChild;
			e.replaceWith(...e.childNodes);
		}
		for (; (i = I.nextNode()) !== null && c.length < s;) {
			if (i.nodeType === 1) {
				if (i.hasAttributes()) for (let e of i.getAttributeNames()) if (e.endsWith(re)) {
					let t = u[o++], n = i.getAttribute(e).split(T), r = /([.?@])?(.*)/.exec(t);
					c.push({
						type: 1,
						index: a,
						name: r[2],
						strings: n,
						ctor: r[1] === "." ? ge : r[1] === "?" ? _e : r[1] === "@" ? ve : B
					}), i.removeAttribute(e);
				} else e.startsWith(T) && (c.push({
					type: 6,
					index: a
				}), i.removeAttribute(e));
				if (de.test(i.tagName)) {
					let e = i.textContent.split(T), t = e.length - 1;
					if (t > 0) {
						i.textContent = w ? w.emptyScript : "";
						for (let n = 0; n < t; n++) i.append(e[n], D()), I.nextNode(), c.push({
							type: 2,
							index: ++a
						});
						i.append(e[t], D());
					}
				}
			} else if (i.nodeType === 8) {
				if (i.data === ie) c.push({
					type: 2,
					index: a
				});
				else {
					let e = -1;
					for (; (e = i.data.indexOf(T, e + 1)) !== -1;) c.push({
						type: 7,
						index: a
					}), e += T.length - 1;
				}
			}
			a++;
		}
	}
	static createElement(e, t) {
		let n = E.createElement("template");
		return n.innerHTML = e, n;
	}
};
function R(e, t, n = e, r) {
	if (t === P) return t;
	let i = r === void 0 ? n._$Cl : n._$Co?.[r], a = O(t) ? void 0 : t._$litDirective$;
	return i?.constructor !== a && (i?._$AO?.(!1), a === void 0 ? i = void 0 : (i = new a(e), i._$AT(e, n, r)), r === void 0 ? n._$Cl = i : (n._$Co ??= [])[r] = i), i !== void 0 && (t = R(e, i._$AS(e, t.values), i, r)), t;
}
var he = class {
	constructor(e, t) {
		this._$AV = [], this._$AN = void 0, this._$AD = e, this._$AM = t;
	}
	get parentNode() {
		return this._$AM.parentNode;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	u(e) {
		let { el: { content: t }, parts: n } = this._$AD, r = (e?.creationScope ?? E).importNode(t, !0);
		I.currentNode = r;
		let i = I.nextNode(), a = 0, o = 0, s = n[0];
		for (; s !== void 0;) {
			if (a === s.index) {
				let t;
				s.type === 2 ? t = new z(i, i.nextSibling, this, e) : s.type === 1 ? t = new s.ctor(i, s.name, s.strings, this, e) : s.type === 6 && (t = new ye(i, this, e)), this._$AV.push(t), s = n[++o];
			}
			a !== s?.index && (i = I.nextNode(), a++);
		}
		return I.currentNode = E, r;
	}
	p(e) {
		let t = 0;
		for (let n of this._$AV) n !== void 0 && (n.strings === void 0 ? n._$AI(e[t]) : (n._$AI(e, n, t), t += n.strings.length - 2)), t++;
	}
}, z = class e {
	get _$AU() {
		return this._$AM?._$AU ?? this._$Cv;
	}
	constructor(e, t, n, r) {
		this.type = 2, this._$AH = F, this._$AN = void 0, this._$AA = e, this._$AB = t, this._$AM = n, this.options = r, this._$Cv = r?.isConnected ?? !0;
	}
	get parentNode() {
		let e = this._$AA.parentNode, t = this._$AM;
		return t !== void 0 && e?.nodeType === 11 && (e = t.parentNode), e;
	}
	get startNode() {
		return this._$AA;
	}
	get endNode() {
		return this._$AB;
	}
	_$AI(e, t = this) {
		e = R(this, e, t), O(e) ? e === F || e == null || e === "" ? (this._$AH !== F && this._$AR(), this._$AH = F) : e !== this._$AH && e !== P && this._(e) : e._$litType$ === void 0 ? e.nodeType === void 0 ? oe(e) ? this.k(e) : this._(e) : this.T(e) : this.$(e);
	}
	O(e) {
		return this._$AA.parentNode.insertBefore(e, this._$AB);
	}
	T(e) {
		this._$AH !== e && (this._$AR(), this._$AH = this.O(e));
	}
	_(e) {
		this._$AH !== F && O(this._$AH) ? this._$AA.nextSibling.data = e : this.T(E.createTextNode(e)), this._$AH = e;
	}
	$(e) {
		let { values: t, _$litType$: n } = e, r = typeof n == "number" ? this._$AC(e) : (n.el === void 0 && (n.el = L.createElement(pe(n.h, n.h[0]), this.options)), n);
		if (this._$AH?._$AD === r) this._$AH.p(t);
		else {
			let e = new he(r, this), n = e.u(this.options);
			e.p(t), this.T(n), this._$AH = e;
		}
	}
	_$AC(e) {
		let t = fe.get(e.strings);
		return t === void 0 && fe.set(e.strings, t = new L(e)), t;
	}
	k(t) {
		k(this._$AH) || (this._$AH = [], this._$AR());
		let n = this._$AH, r, i = 0;
		for (let a of t) i === n.length ? n.push(r = new e(this.O(D()), this.O(D()), this, this.options)) : r = n[i], r._$AI(a), i++;
		i < n.length && (this._$AR(r && r._$AB.nextSibling, i), n.length = i);
	}
	_$AR(e = this._$AA.nextSibling, t) {
		for (this._$AP?.(!1, !0, t); e !== this._$AB;) {
			let t = C(e).nextSibling;
			C(e).remove(), e = t;
		}
	}
	setConnected(e) {
		this._$AM === void 0 && (this._$Cv = e, this._$AP?.(e));
	}
}, B = class {
	get tagName() {
		return this.element.tagName;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	constructor(e, t, n, r, i) {
		this.type = 1, this._$AH = F, this._$AN = void 0, this.element = e, this.name = t, this._$AM = r, this.options = i, n.length > 2 || n[0] !== "" || n[1] !== "" ? (this._$AH = Array(n.length - 1).fill(/* @__PURE__ */ new String()), this.strings = n) : this._$AH = F;
	}
	_$AI(e, t = this, n, r) {
		let i = this.strings, a = !1;
		if (i === void 0) e = R(this, e, t, 0), a = !O(e) || e !== this._$AH && e !== P, a && (this._$AH = e);
		else {
			let r = e, o, s;
			for (e = i[0], o = 0; o < i.length - 1; o++) s = R(this, r[n + o], t, o), s === P && (s = this._$AH[o]), a ||= !O(s) || s !== this._$AH[o], s === F ? e = F : e !== F && (e += (s ?? "") + i[o + 1]), this._$AH[o] = s;
		}
		a && !r && this.j(e);
	}
	j(e) {
		e === F ? this.element.removeAttribute(this.name) : this.element.setAttribute(this.name, e ?? "");
	}
}, ge = class extends B {
	constructor() {
		super(...arguments), this.type = 3;
	}
	j(e) {
		this.element[this.name] = e === F ? void 0 : e;
	}
}, _e = class extends B {
	constructor() {
		super(...arguments), this.type = 4;
	}
	j(e) {
		this.element.toggleAttribute(this.name, !!e && e !== F);
	}
}, ve = class extends B {
	constructor(e, t, n, r, i) {
		super(e, t, n, r, i), this.type = 5;
	}
	_$AI(e, t = this) {
		if ((e = R(this, e, t, 0) ?? F) === P) return;
		let n = this._$AH, r = e === F && n !== F || e.capture !== n.capture || e.once !== n.once || e.passive !== n.passive, i = e !== F && (n === F || r);
		r && this.element.removeEventListener(this.name, this, n), i && this.element.addEventListener(this.name, this, e), this._$AH = e;
	}
	handleEvent(e) {
		typeof this._$AH == "function" ? this._$AH.call(this.options?.host ?? this.element, e) : this._$AH.handleEvent(e);
	}
}, ye = class {
	constructor(e, t, n) {
		this.element = e, this.type = 6, this._$AN = void 0, this._$AM = t, this.options = n;
	}
	get _$AU() {
		return this._$AM._$AU;
	}
	_$AI(e) {
		R(this, e);
	}
};
(0, S.litHtmlPolyfillSupport)?.(L, z), (S.litHtmlVersions ??= []).push("3.3.3");
var be = (e, t, n) => {
	let r = n?.renderBefore ?? t, i = r._$litPart$;
	if (i === void 0) {
		let e = n?.renderBefore ?? null;
		r._$litPart$ = i = new z(t.insertBefore(D(), e), e, void 0, n ?? {});
	}
	return i._$AI(e), i;
}, V = globalThis, H = class extends x {
	constructor() {
		super(...arguments), this.renderOptions = { host: this }, this._$Do = void 0;
	}
	createRenderRoot() {
		let e = super.createRenderRoot();
		return this.renderOptions.renderBefore ??= e.firstChild, e;
	}
	update(e) {
		let t = this.render();
		this.hasUpdated || (this.renderOptions.isConnected = this.isConnected), super.update(e), this._$Do = be(t, this.renderRoot, this.renderOptions);
	}
	connectedCallback() {
		super.connectedCallback(), this._$Do?.setConnected(!0);
	}
	disconnectedCallback() {
		super.disconnectedCallback(), this._$Do?.setConnected(!1);
	}
	render() {
		return P;
	}
};
H._$litElement$ = !0, H.finalized = !0, V.litElementHydrateSupport?.({ LitElement: H }), (0, V.litElementPolyfillSupport)?.({ LitElement: H }), (V.litElementVersions ??= []).push("4.2.2");
// node_modules/@lit/reactive-element/decorators/property.js
var xe = {
	attribute: !0,
	type: String,
	converter: y,
	reflect: !1,
	hasChanged: b
}, Se = (e = xe, t, n) => {
	let { kind: r, metadata: i } = n, a = globalThis.litPropertyMetadata.get(i);
	if (a === void 0 && globalThis.litPropertyMetadata.set(i, a = /* @__PURE__ */ new Map()), r === "setter" && ((e = Object.create(e)).wrapped = !0), a.set(n.name, e), r === "accessor") {
		let { name: r } = n;
		return {
			set(n) {
				let i = t.get.call(this);
				t.set.call(this, n), this.requestUpdate(r, i, e, !0, n);
			},
			init(t) {
				return t !== void 0 && this.C(r, void 0, e, t), t;
			}
		};
	}
	if (r === "setter") {
		let { name: r } = n;
		return function(n) {
			let i = this[r];
			t.call(this, n), this.requestUpdate(r, i, e, !0, n);
		};
	}
	throw Error("Unsupported decorator location: " + r);
};
function U(e) {
	return (t, n) => typeof n == "object" ? Se(e, t, n) : ((e, t, n) => {
		let r = t.hasOwnProperty(n);
		return t.constructor.createProperty(n, e), r ? Object.getOwnPropertyDescriptor(t, n) : void 0;
	})(e, t, n);
}
// node_modules/@lit/reactive-element/decorators/state.js
function W(e) {
	return U({
		...e,
		state: !0,
		attribute: !1
	});
}
// node_modules/@lit/reactive-element/decorators/base.js
var Ce = (e, t, n) => (n.configurable = !0, n.enumerable = !0, Reflect.decorate && typeof t != "object" && Object.defineProperty(e, t, n), n);
// node_modules/@lit/reactive-element/decorators/query.js
function we(e, t) {
	return (n, r, i) => {
		let a = (t) => t.renderRoot?.querySelector(e) ?? null;
		if (t) {
			let { get: e, set: t } = typeof r == "object" ? n : i ?? (() => {
				let e = Symbol();
				return {
					get() {
						return this[e];
					},
					set(t) {
						this[e] = t;
					}
				};
			})();
			return Ce(n, r, { get() {
				let n = e.call(this);
				return n === void 0 && (n = a(this), (n !== null || this.hasUpdated) && t.call(this, n)), n;
			} });
		}
		return Ce(n, r, { get() {
			return a(this);
		} });
	};
}
// \0@oxc-project+runtime@0.160.0/helpers/esm/decorate.js
function G(e, t, n, r) {
	var i = arguments.length, a = i < 3 ? t : r === null ? r = Object.getOwnPropertyDescriptor(t, n) : r, o;
	if (typeof Reflect == "object" && typeof Reflect.decorate == "function") a = Reflect.decorate(e, t, n, r);
	else for (var s = e.length - 1; s >= 0; s--) (o = e[s]) && (a = (i < 3 ? o(a) : i > 3 ? o(t, n, a) : o(t, n)) || a);
	return i > 3 && a && Object.defineProperty(t, n, a), a;
}
// src/header.ts
var K = "dynamic-dashboard-header", q = class e extends H {
	constructor(...e) {
		super(...e), this.config = {}, this.now = /* @__PURE__ */ new Date();
	}
	static {
		this.timeFormat = new Intl.DateTimeFormat(void 0, {
			hour: "numeric",
			minute: "2-digit"
		});
	}
	static {
		this.dateFormat = new Intl.DateTimeFormat(void 0, { dateStyle: "full" });
	}
	static {
		this.styles = o`
    ha-card { padding: 16px; }
    .clock { font-size: 2rem; font-weight: 600; }
    .details { display: flex; flex-wrap: wrap; gap: 8px; margin-block-start: 12px; }
    .chip {
      background: var(--secondary-background-color, #eee);
      border-radius: 1em;
      padding: 4px 10px;
    }
  `;
	}
	static getStubConfig() {
		return {};
	}
	setConfig(e) {
		this.config = e;
	}
	getCardSize() {
		return 2;
	}
	getGridOptions() {
		return {
			columns: "full",
			rows: "auto"
		};
	}
	connectedCallback() {
		super.connectedCallback(), this.now = /* @__PURE__ */ new Date(), this.clock = window.setInterval(() => {
			this.now = /* @__PURE__ */ new Date();
		}, 1e3);
	}
	disconnectedCallback() {
		window.clearInterval(this.clock), super.disconnectedCallback();
	}
	render() {
		let t = this.hass?.states, { entity: n, weather: r, persons: i } = this.config, a = n ? t?.[n]?.state ?? "unknown" : void 0, o = r ? t?.[r] : void 0, s = o?.attributes.temperature, c = o?.attributes.temperature_unit ?? "";
		return N`<ha-card>
      <time class="clock" datetime=${this.now.toISOString()}>${e.timeFormat.format(this.now)}</time>
      <div>${e.dateFormat.format(this.now)}</div>
      <div class="details">
        ${a ? N`<span class="chip">House: ${a}</span>` : F}
        ${r ? N`<span class="chip">Weather: ${o?.state ?? "unknown"}${s == null ? F : ` · ${s}${c}`}</span>` : F}
        ${i?.map((e) => {
			let n = t?.[e];
			return N`<span class="chip">${n?.attributes.friendly_name ?? e}: ${n?.state ?? "unknown"}</span>`;
		})}
      </div>
    </ha-card>`;
	}
};
G([U({ attribute: !1 })], q.prototype, "hass", void 0), G([W()], q.prototype, "config", void 0), G([W()], q.prototype, "now", void 0), customElements.get(K) || customElements.define(K, q);
var Te = window, Ee = Te.customCards ??= [];
Ee.some((e) => e.type === K) || Ee.push({
	type: K,
	name: "Dynamic Dashboard header",
	description: "Clock, weather and presence."
});
// src/eta-banner.ts
var De = "dynamic-dashboard-eta-banner", J = class extends H {
	static {
		this.styles = o`
    ha-card { padding: 16px; }
    strong { font-size: 1.25rem; }
    .metrics { display: flex; flex-wrap: wrap; gap: 8px 24px; margin-block-start: 8px; }
    .metrics span { font-size: 1.5rem; }
  `;
	}
	setConfig(e) {
		this.entity = e.entity;
	}
	getGridOptions() {
		return {
			columns: "full",
			rows: "auto"
		};
	}
	render() {
		let e = this.entity ? this.hass?.states[this.entity]?.attributes : void 0;
		if (!e) return F;
		let t = [
			[
				e.minutes_left,
				"",
				" min"
			],
			[
				e.distance_km,
				"",
				" km"
			],
			[
				e.battery,
				"Battery ",
				"%"
			]
		].flatMap(([e, t, n]) => typeof e == "number" && Number.isFinite(e) ? [`${t}${e}${n}`] : []);
		return t.length ? N`<ha-card>
      <strong>Car heading home</strong>
      <div class="metrics">${t.map((e) => N`<span>${e}</span>`)}</div>
    </ha-card>` : F;
	}
};
G([U({ attribute: !1 })], J.prototype, "hass", void 0), G([W()], J.prototype, "entity", void 0), customElements.get(De) || customElements.define(De, J);
// src/popup.ts
var Oe = "dynamic-dashboard-popup", ke = new Intl.DateTimeFormat("en-GB", {
	hour: "2-digit",
	minute: "2-digit",
	hourCycle: "h23"
}), Y = class extends H {
	constructor(...e) {
		super(...e), this.pending = !1, this.failed = !1, this.bedtimeDismissed = !1;
	}
	static {
		this.styles = o`
    :host { display: block; }
    dialog {
      box-sizing: border-box;
      inset: 0;
      margin: 0;
      border: 0;
      padding: clamp(16px, 4vw, 40px);
      inline-size: 100%;
      block-size: 100%;
      max-inline-size: none;
      max-block-size: none;
      background: var(--primary-background-color, #fff);
      color: var(--primary-text-color, #222);
      font: inherit;
      font-size: 1.25rem;
    }
    .content { max-inline-size: 36rem; margin-inline: auto; }
    header, li, footer { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; }
    header, li { justify-content: space-between; }
    ul { list-style: none; padding: 0; }
    li { padding-block: 12px; border-block-end: 1px solid var(--divider-color, #ccc); }
    footer > button { flex: 1; }
    .primary { background: var(--primary-color, #246299); color: var(--text-primary-color, #fff); }
    button {
      min-block-size: 64px;
      min-inline-size: 64px;
      padding-inline: 16px;
      border: 1px solid currentColor;
      border-radius: 12px;
      background: var(--card-background-color, #fff);
      color: inherit;
      font: inherit;
      cursor: pointer;
    }
  `;
	}
	setConfig(e) {
		this.config = e;
	}
	getGridOptions() {
		return {
			columns: 1,
			rows: "auto"
		};
	}
	connectedCallback() {
		super.connectedCallback(), this.requestUpdate();
	}
	disconnectedCallback() {
		this.dialog?.close(), super.disconnectedCallback();
	}
	entityId(e) {
		return this.config?.entities[e];
	}
	entityState(e) {
		let t = this.entityId(e);
		return t ? this.hass?.states[t] : void 0;
	}
	get mode() {
		if (this.entityState("house_context")?.state === "bedtime") return "bedtime";
		if (this.entityId("dismiss_car_plug_reminder") && this.entityState("car_plug_reminder")?.state === "on") return "car-plug";
	}
	updated() {
		if (!this.dialog) return;
		let e = this.mode;
		e !== "bedtime" && (this.bedtimeDismissed = !1), this.isConnected && e && !this.bedtimeDismissed ? this.dialog.open || this.dialog.showModal() : this.dialog.open && this.dialog.close();
	}
	async call(e, t, n = {}) {
		if (!this.hass || this.pending) return !1;
		this.pending = !0, this.failed = !1;
		try {
			return await this.hass.callService(e, t, n), !0;
		} catch {
			return this.failed = !0, !1;
		} finally {
			this.pending = !1;
		}
	}
	async snooze() {
		this.mode === "bedtime" && await this.call("dynamic_dashboard", "snooze") && (this.bedtimeDismissed = this.mode === "bedtime");
	}
	count(e) {
		return Number(this.entityState(e)?.state) || 0;
	}
	action(e, t, n, r = {}) {
		return N`<button ?disabled=${this.pending} @click=${() => this.call(t, n, r)}>${e}</button>`;
	}
	list(e, t) {
		let n = this.entityState(e)?.attributes[t];
		return Array.isArray(n) ? n.filter((e) => typeof e == "string") : [];
	}
	get carDetails() {
		let { battery: e, last_seen: t } = this.entityState("car_context")?.attributes ?? {}, n = typeof t == "string" ? Date.parse(t) : NaN;
		return {
			battery: typeof e == "number" && Number.isFinite(e) ? ` · ${e}% battery` : "",
			asOf: Number.isFinite(n) ? ` (as of ${ke.format(n)})` : ""
		};
	}
	checklist() {
		let { battery: e, asOf: t } = this.carDetails, n = this.config?.car_lock, r = this.count("lights_on"), i = this.count("doors_open"), a = this.list("doors_open", "entities").map((e) => this.hass?.states[e]?.attributes.friendly_name ?? e), o = this.count("media_on"), s = this.list("media_on", "entities").filter((e) => e.startsWith("media_player."));
		return N`<ul>
      ${r > 0 ? N`<li><span>Lights on: ${r}</span>${this.action("Off", "dynamic_dashboard", "lights_off")}</li>` : F}
      ${this.entityState("car_needs_plug")?.state === "on" ? N`<li>Plug in the car${e}${t}</li>` : F}
      ${this.entityState("car_unsecured")?.state === "on" ? N`<li>
        <span>Car unsecured${t}</span>
        ${n ? this.action("Lock", "lock", "lock", { entity_id: n }) : F}
      </li>` : F}
      ${i > 0 ? N`<li>Doors open: ${a.join(", ") || i}</li>` : F}
      ${o > 0 ? N`<li><span>Media on: ${o}</span>
        ${s.length ? this.action("Off", "media_player", "turn_off", { entity_id: s }) : F}
      </li>` : F}
    </ul>`;
	}
	cancel(e) {
		e.preventDefault(), this.snooze();
	}
	render() {
		let e = this.mode === "bedtime", t = this.entityId("dismiss_car_plug_reminder"), { battery: n, asOf: r } = this.carDetails;
		return N`<dialog aria-labelledby="popup-title" @cancel=${this.cancel}>
      <div class="content">
        <header>
          <h1 id="popup-title" tabindex="-1" autofocus>${e ? "Bedtime" : "Plug in the car"}</h1>
          ${e ? N`<button ?disabled=${this.pending} @click=${this.snooze}>Close</button>` : F}
        </header>
        ${e ? N`
          ${this.checklist()}
          ${this.entityState("all_clear")?.state === "on" ? N`<p>All good — sleep well</p>` : F}
          <footer>
            <button class="primary" ?disabled=${this.pending}
              @click=${() => this.call("dynamic_dashboard", "good_night")}>Good night</button>
            <button ?disabled=${this.pending} @click=${this.snooze}>Not yet</button>
          </footer>
        ` : t ? N`
          <p>Remember to plug in the car${n}${r}.</p>
          <footer>${this.action("OK", "button", "press", { entity_id: t })}</footer>
        ` : F}
        ${this.failed ? N`<p role="alert">Action failed. Please try again.</p>` : F}
      </div>
    </dialog>`;
	}
};
G([U({ attribute: !1 })], Y.prototype, "hass", void 0), G([W()], Y.prototype, "config", void 0), G([W()], Y.prototype, "pending", void 0), G([W()], Y.prototype, "failed", void 0), G([W()], Y.prototype, "bedtimeDismissed", void 0), G([we("dialog")], Y.prototype, "dialog", void 0), customElements.get(Oe) || customElements.define(Oe, Y);
// src/dashboard.ts
var Ae = "house_context", je = "dynamic_dashboard.lights_off", Me = {
	morning: "Morning",
	daytime: "Daytime",
	evening: "Evening",
	leaving: "Heading out?",
	arriving: "Welcome home",
	away: "Away",
	bedtime: "Bedtime"
}, X = (e, t) => ({
	condition: "state",
	entity: e,
	state: t
}), Ne = {
	grid_options: {
		columns: 6,
		rows: 2
	},
	icon_tap_action: { action: "none" }
}, Pe = {
	type: "button",
	grid_options: {
		columns: 12,
		rows: 2
	},
	hold_action: { action: "none" }
};
function Z(...e) {
	return e.filter((e) => !!e).map((e) => ({
		type: "tile",
		entity: e,
		...Ne
	}));
}
function Fe(e, t) {
	let n = /* @__PURE__ */ new Map();
	for (let r of e) {
		let e = t.entities?.[r], i = e?.area_id ?? (e?.device_id ? t.devices?.[e.device_id]?.area_id : void 0), a = i && t.areas?.[i] ? i : null;
		n.has(a) || n.set(a, []), n.get(a).push(r);
	}
	return Array.from(n).flatMap(([e, n]) => [{
		type: "heading",
		heading: (e ? t.areas?.[e]?.name : void 0) ?? "Unassigned lights"
	}, ...Z(...n).map((e) => ({
		...e,
		tap_action: { action: "toggle" },
		hold_action: { action: "more-info" }
	}))]);
}
function Q(e, t, n = {}) {
	let r = e[Ae], { car_context: i, lights_on: a, doors_open: o, all_clear: s } = e, { weather: c, calendar: l, car_battery: u, car_range: d, car_cable: f, preheat: ee } = t, p = Z(...t.pv_sensors ?? []), m = t.lights ?? [], h = Fe(m, n), g = m.length ? [{
		...Pe,
		name: "All off",
		icon: "mdi:lightbulb-off-outline",
		tap_action: {
			action: "perform-action",
			perform_action: je
		}
	}] : [], _ = (...e) => i ? Z(...e).map((e) => ({
		...e,
		visibility: [X(i, "home")]
	})) : [], v = {
		morning: [
			...c ? [{
				type: "weather-forecast",
				entity: c,
				forecast_type: "daily"
			}] : [],
			...l ? [{
				type: "calendar",
				entities: [l],
				initial_view: "listWeek"
			}] : [],
			..._(u, d),
			...Z(ee, a)
		],
		daytime: [
			...p,
			..._(f),
			...h
		],
		evening: [...h, ...Z(...t.media ?? [])],
		leaving: [
			...Z(a),
			...g,
			..._(i)
		],
		arriving: m.length ? [{
			...Pe,
			name: "Lights on",
			icon: "mdi:lightbulb-on-outline",
			tap_action: {
				action: "perform-action",
				perform_action: "light.turn_on",
				target: { entity_id: [...m] }
			},
			visibility: [X("sun.sun", "below_horizon")]
		}] : [],
		away: [
			...Z(a, o),
			...g,
			...p,
			..._(i)
		],
		bedtime: s ? Z(s) : [{
			type: "markdown",
			content: "Time to wind down."
		}]
	};
	return { views: [{
		title: "Hallway",
		path: "hallway",
		type: "sections",
		max_columns: 1,
		sections: r ? [{
			type: "grid",
			cards: [
				{
					type: "custom:dynamic-dashboard-header",
					entity: r,
					persons: t.persons ?? [],
					...t.weather ? { weather: t.weather } : {}
				},
				...i ? [{
					type: "custom:dynamic-dashboard-eta-banner",
					entity: i,
					visibility: [X(i, "heading_home")]
				}] : [],
				{
					type: "custom:dynamic-dashboard-popup",
					entities: e,
					car_lock: t.car_lock
				}
			]
		}, ...Object.keys(Me).map((e) => ({
			type: "grid",
			visibility: [X(r, e)],
			cards: [{
				type: "heading",
				heading: Me[e]
			}, ...v[e]]
		}))] : [{
			type: "grid",
			cards: [{
				type: "markdown",
				content: "Set up the Dynamic Dashboard integration and enable its House context sensor."
			}]
		}]
	}] };
}
// src/strategy.ts
var Ie = "dynamic_dashboard", Le = "dynamic_dashboard/config", $ = "dynamic-dashboard", Re = `ll-strategy-dashboard-${$}`, ze = class extends HTMLElement {
	static async generate(e, t) {
		let n = Object.fromEntries(Object.values(t.entities).flatMap((e) => e?.platform === Ie && e.translation_key ? [[e.translation_key, e.entity_id]] : []));
		try {
			let { options: e } = await t.callWS({ type: Le });
			return e ? Q(n, e, t) : Q({}, {});
		} catch (e) {
			return console.warn("Could not load Dynamic Dashboard configuration", e), Q({}, {});
		}
	}
};
customElements.get(Re) || customElements.define(Re, ze);
var Be = window, Ve = Be.customStrategies ??= [];
Ve.some((e) => e.type === $ && e.strategyType === "dashboard") || Ve.push({
	type: $,
	strategyType: "dashboard",
	name: "Dynamic dashboard",
	description: "A hallway dashboard that adapts to your house context."
});
