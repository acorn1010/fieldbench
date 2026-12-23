/** Shared accounting keeps the controls comparable. Each submission runs on its own. */
function createCache(createPolicy) {
  const residents = new Map()
  let used = 0
  let policy

  function makeRoom(limit) {
    while (used > limit) {
      const victim = policy.evict(residents)
      residents.delete(victim.id)
      used -= victim.size
    }
  }

  return function decide({ tick, capacity, requests }) {
    if (tick === 0) {
      residents.clear()
      used = 0
      policy = createPolicy()
    }

    // Hits are determined before any admission, even for requests late in the batch.
    policy.begin?.(residents, capacity)
    const misses = []
    for (const request of requests) {
      const entry = residents.get(request[0])
      if (entry) {
        policy.hit(entry, request)
      } else if (request[1] <= capacity) {
        misses.push(request)
      }
    }

    makeRoom(capacity)
    for (const request of misses) {
      const [id, size] = request
      makeRoom(capacity - size)
      const entry = { id, size }
      policy.admit(entry, request)
      residents.set(id, entry)
      used += size
    }
    return [...residents.keys()]
  }
}

// LFU with exponential decay. A hit contributes half as much after 16 ticks,
// including idle ticks. Equal scores lose the oldest admission first.
function frequency() {
  const decay = 2 ** (-1 / 16)
  return {
    begin(residents) {
      for (const entry of residents.values()) {
        entry.score *= decay
      }
    },
    hit(entry) {
      entry.score += 1
    },
    admit(entry) {
      entry.score = 1
    },
    evict(residents) {
      let victim
      for (const entry of residents.values()) {
        if (!victim || entry.score < victim.score) {
          victim = entry
        }
      }
      return victim
    },
  }
}

// CLOCK (second chance). The front of the map is the clock hand.
// A recently referenced object gets one more trip around the queue.
function clock() {
  function touch(entry) {
    entry.referenced = true
  }

  return {
    hit: touch,
    admit: touch,
    evict(residents) {
      for (const entry of residents.values()) {
        if (!entry.referenced) {
          return entry
        }
        entry.referenced = false
        residents.delete(entry.id)
        residents.set(entry.id, entry)
      }
    },
  }
}

// GreedyDual-Size (Cao and Irani), adapted to partial updates. Estimate
// the value of a repeat of the last operation. A repeated update can also
// save one write by combining it with the previous update.
function greedyDual() {
  let inflation = 0

  function price(entry, [, size, readCost, writeCost, write]) {
    entry.priority = inflation + (readCost + write * writeCost) / size
  }

  return {
    hit: price,
    admit: price,
    evict(residents) {
      let victim
      for (const entry of residents.values()) {
        if (!victim || entry.priority < victim.priority) {
          victim = entry
        }
      }
      inflation = victim.priority
      return victim
    },
  }
}

// Segmented FIFO. A second request promotes a new object. Protect up to
// three quarters of the blocks from one-time scans, demoting in FIFO order.
function segmented() {
  const cold = new Set()
  const hot = new Set()
  let hotSize = 0
  let hotLimit = 0

  function demoteOverflow() {
    while (hotSize > hotLimit) {
      const entry = hot.values().next().value
      hot.delete(entry)
      hotSize -= entry.size
      cold.add(entry)
    }
  }

  return {
    begin(residents, capacity) {
      hotLimit = capacity * 0.75
      demoteOverflow()
    },
    hit(entry) {
      if (cold.delete(entry)) {
        hot.add(entry)
        hotSize += entry.size
        demoteOverflow()
      }
    },
    admit(entry) {
      cold.add(entry)
    },
    evict() {
      if (cold.size) {
        const entry = cold.values().next().value
        cold.delete(entry)
        return entry
      }
      const entry = hot.values().next().value
      hot.delete(entry)
      hotSize -= entry.size
      return entry
    },
  }
}

function submission(policy) {
  return { 'index.js': `module.exports = (${createCache})(${policy})\n` }
}

/** Standalone CommonJS controls for comparing policy rankings across workloads. */
export const policies = {
  frequency: submission(frequency),
  clock: submission(clock),
  greedyDual: submission(greedyDual),
  segmented: submission(segmented),
}
