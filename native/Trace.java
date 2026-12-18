/**
 * Record the operations emitted by the upstream YCSB CoreWorkload.
 * There is no network connection and no user data. Only synthetic keys leave this process.
 */
import java.io.FileInputStream;
import java.util.HashMap;
import java.util.Map;
import java.util.Properties;
import java.util.Set;
import java.util.Vector;
import site.ycsb.ByteIterator;
import site.ycsb.DB;
import site.ycsb.Status;
import site.ycsb.workloads.CoreWorkload;

public final class Trace extends DB {
    private String action;

    private Status record(String op, String key, int count) {
        String id = key.substring(4);
        if (action != null) {
            if (!op.equals("W") || !action.equals("R " + id + " 1")) {
                throw new IllegalArgumentException("Unexpected compound request");
            }
            op = "M";
        }
        action = op + " " + id + " " + count;
        return Status.OK;
    }

    public Status read(String table, String key, Set<String> fields, Map<String, ByteIterator> result) {
        return record("R", key, 1);
    }

    public Status scan(String table, String key, int count, Set<String> fields,
                       Vector<HashMap<String, ByteIterator>> result) {
        return record("S", key, count);
    }

    public Status update(String table, String key, Map<String, ByteIterator> values) {
        return record("W", key, 1);
    }

    public Status insert(String table, String key, Map<String, ByteIterator> values) {
        return record("I", key, 1);
    }

    public Status delete(String table, String key) {
        throw new UnsupportedOperationException();
    }

    public static void main(String[] args) throws Exception {
        Properties properties = new Properties();
        try (FileInputStream input = new FileInputStream(args[0])) {
            properties.load(input);
        }
        int rows = Integer.parseInt(args[1]);
        int length = Integer.parseInt(args[2]);
        properties.setProperty("recordcount", args[1]);
        properties.setProperty("operationcount", args[2]);
        properties.setProperty("measurementtype", "histogram");
        site.ycsb.measurements.Measurements.setProperties(properties);
        CoreWorkload workload = new CoreWorkload();
        workload.init(properties);
        Trace trace = new Trace();
        for (int i = 0; i < rows + length; i++) {
            trace.action = null;
            boolean ok = i < rows ? workload.doInsert(trace, null) : workload.doTransaction(trace, null);
            if (!ok || trace.action == null) {
                throw new IllegalStateException("Missing operation");
            }
            System.out.println(trace.action);
        }
    }
}
