const $ = (id) => document.getElementById(id);

async function api(url, opciones = {}) {
  const r = await fetch(url, opciones);
  let data;
  try { data = await r.json(); } catch { data = {}; }
  if (!r.ok) throw new Error(`${r.status} ${data.detail || "Error"}`);
  return data;
}

function clienteActual() {
  const nombre = $("cliente").value.trim();
  if (!nombre) throw new Error("Escribe un nombre de cliente");
  return nombre;
}

async function cargar() {
  const data = await api("/api/boletos");
  $("resumen").textContent = `${data.total} boletos · reserva ${data.reserva_segundos}s`;
  const cont = $("boletos");
  cont.innerHTML = "";

  data.boletos.forEach((b) => {
    const div = document.createElement("article");
    div.className = "boleto";
    div.innerHTML = `
      <h3>${b.id}</h3>
      <div class="estado ${b.estado}">${b.estado}</div>
      <div>${b.cliente ? `Cliente: ${b.cliente}` : "Sin propietario"}</div>
      <div class="acciones">
        <button data-a="apartar">Apartar</button>
        <button data-a="comprar" class="secundario">Comprar</button>
        <button data-a="cancelar" class="peligro">Cancelar</button>
      </div>`;

    div.querySelector('[data-a="apartar"]').onclick = () => operar("apartar", b.id);
    div.querySelector('[data-a="comprar"]').onclick = () => operar("comprar", b.id);
    div.querySelector('[data-a="cancelar"]').onclick = () => operar("cancelar", b.id);
    cont.appendChild(div);
  });
}

async function operar(tipo, boleto) {
  try {
    const cliente = clienteActual();
    if (tipo === "apartar") {
      await api("/api/reservas", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({cliente, boleto})
      });
    } else if (tipo === "comprar") {
      await api("/api/compras", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body:JSON.stringify({cliente, boleto})
      });
    } else {
      await api(`/api/reservas/${boleto}?cliente=${encodeURIComponent(cliente)}`, {method:"DELETE"});
    }
    await cargar();
  } catch (e) {
    alert(e.message);
    await cargar();
  }
}

$("actualizar").onclick = cargar;

$("reiniciar").onclick = async () => {
  try {
    const cantidad = Number($("cantidad").value);
    await api("/api/configurar", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({cantidad})
    });
    $("salida").textContent = "Sistema reiniciado.";
    await cargar();
  } catch (e) { alert(e.message); }
};

$("concurrencia").onclick = async () => {
  const boleto = $("boletoPrueba").value.trim().toUpperCase();
  const nombres = ["Cliente1", "Cliente2", "Cliente3", "Cliente4", "Cliente5"];
  const cantidad = Number($("cantidad").value);

  // Reinicia el conjunto para garantizar que el boleto de prueba este disponible.
  await api("/api/configurar", {
    method:"POST",
    headers:{"Content-Type":"application/json"},
    body:JSON.stringify({cantidad})
  });

  $("salida").textContent = `Sistema reiniciado. Solicitando ${boleto} desde 5 clientes...\n`;

  const respuestas = await Promise.all(nombres.map(async (cliente) => {
    const r = await fetch("/api/reservas", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      body:JSON.stringify({cliente, boleto})
    });
    const data = await r.json();
    return `${cliente}: HTTP ${r.status} - ${data.mensaje || data.detail}`;
  }));

  $("salida").textContent += respuestas.join("\n");
  await cargar();
};

cargar().catch(e => $("salida").textContent = e.message);
